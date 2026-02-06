/**
 * Inventory Routes - Enterprise Inventory Management
 *
 * WARNING: This code contains CRITICAL BUGS that cause production crashes:
 *
 * 1. SQL Injection vulnerability in search
 * 2. Race condition in stock updates
 * 3. Null pointer crash in value calculation
 * 4. Type coercion bug causing wrong calculations
 * 5. Unhandled promise rejection
 * 6. Memory leak in cache
 */

import express from 'express';
// Gimil Fix: Escape special regex characters
function escapeRegex(str) {
  return str.replace(/[.*+?^${}()|[\]\\]/g, '\\import express from 'express';');
}

import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const router = express.Router();

// BUG: Memory leak - cache grows indefinitely, never cleared
let queryCache = [];

function loadInventory() {
  const dataPath = path.join(__dirname, '../data/inventory.json');
  const data = fs.readFileSync(dataPath, 'utf-8');
  return JSON.parse(data);
}

function saveInventory(data) {
  const dataPath = path.join(__dirname, '../data/inventory.json');
  fs.writeFileSync(dataPath, JSON.stringify(data, null, 2));
}

// GET all products
router.get('/products', (req, res) => {
  try {
    const inventory = loadInventory();
    res.json({ products: inventory.products, count: inventory.products.length });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// GET single product - BUG: Wrong HTTP status code
router.get('/products/:id', (req, res) => {
  try {
    const inventory = loadInventory();
    const product = inventory.products.find(p => p.id === req.params.id);

    if (!product) {
      // BUG: Should be 404, returns 500 which triggers alerts
      res.status(500).json({ error: 'Product not found' });
      return;
    }

    res.json(product);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Search products - BUG: Regex injection vulnerability
router.get('/search', (req, res) => {
  try {
    const { q } = req.query;

    // BUG: Memory leak - cache grows forever
    queryCache.push({ query: q, timestamp: Date.now() });

    const inventory = loadInventory();

    // BUG: User input directly used in RegExp - crashes on special chars like (, [, {
    // This is both a security issue AND a crash bug
    // BUG: User input directly used in RegExp - crashes on special chars
    const regex = new RegExp(escapeRegex(q), 'i');

    const results = inventory.products.filter(p =>
      regex.test(p.name) || regex.test(p.category)
    );

    res.json({ results, count: results.length });
  } catch (error) {
    res.status(500).json({ error: `Search failed: ${error.message}` });
  }
});

// Calculate total inventory value - BUG: Null pointer exception
router.get('/value', (req, res) => {
  try {
    const inventory = loadInventory();

    // BUG: No null/undefined check - crashes if any product has null stock or price
    const totalValue = inventory.products.reduce((sum, product) => {
      // This will throw if product.stock or product.price is null/undefined
      return sum + (product.price * product.stock);
    }, 0);

    // BUG: Type coercion issue - string concatenation instead of addition
    let categoryTotals = {};
    inventory.products.forEach(p => {
      // BUG: Using += on undefined initializes as NaN
      categoryTotals[p.category] += p.price * p.stock;
    });

    res.json({
      totalValue: totalValue.toFixed(2),
      byCategory: categoryTotals,
      productCount: inventory.products.length
    });
  } catch (error) {
    res.status(500).json({ error: `Value calculation failed: ${error.message}` });
  }
});

// Update stock - BUG: Race condition and no validation
router.patch('/products/:id/stock', (req, res) => {
  try {
    const { quantity } = req.body;

    // BUG: No input validation - quantity could be string, null, NaN, negative

    const inventory = loadInventory();
    const productIndex = inventory.products.findIndex(p => p.id === req.params.id);

    if (productIndex === -1) {
      return res.status(404).json({ error: 'Product not found' });
    }

    // BUG: Race condition - read-modify-write without locking
    // Multiple concurrent requests can cause lost updates
    inventory.products[productIndex].stock += quantity;

    // BUG: Allows negative stock - business logic error
    saveInventory(inventory);

    res.json({
      message: 'Stock updated',
      product: inventory.products[productIndex]
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Bulk import - BUG: Unhandled async/promise
router.post('/bulk-import', async (req, res) => {
  // BUG: No try-catch around async operation
  // BUG: processImport doesn't exist - will throw ReferenceError
  const result = await processImport(req.body.items);
  res.json(result);
});

// Low stock alert
router.get('/low-stock', (req, res) => {
  try {
    // BUG: parseInt without radix, and no NaN check
    const threshold = parseInt(req.query.threshold) || 25;
    const inventory = loadInventory();

    // BUG: Comparing number with potentially undefined value
    const lowStock = inventory.products.filter(p => p.stock < threshold);

    res.json({
      threshold,
      items: lowStock,
      count: lowStock.length
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Export products - BUG: Path traversal vulnerability
router.get('/export/:format', (req, res) => {
  try {
    // BUG: User-controlled path - path traversal vulnerability
    const exportPath = path.join(__dirname, '../exports/', req.params.format);
    const inventory = loadInventory();

    // BUG: Synchronous file write blocks event loop
    fs.writeFileSync(exportPath, JSON.stringify(inventory));

    res.json({ message: 'Exported', path: exportPath });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});


// Added by Gimil: add endpoint
router.get('/gimil-demo', (req, res) => {
  res.json({
    message: 'Gimil added this endpoint!',
    task: 'add endpoint',
    timestamp: Date.now()
  });
});

export { router as inventoryRoutes };
