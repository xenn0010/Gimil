/**
 * Inventory Routes
 *
 * BUGGY CODE - Contains intentional bugs for Gimil to fix:
 * 1. BUG: calculateTotalValue crashes on null stock
 * 2. BUG: searchProducts doesn't handle special characters
 * 3. BUG: updateStock allows negative values
 * 4. BUG: getProduct returns wrong error code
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

// Load inventory data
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

// GET single product
// BUG: Returns 500 instead of 404 when product not found
router.get('/products/:id', (req, res) => {
  try {
    const inventory = loadInventory();
    const product = inventory.products.find(p => p.id === req.params.id);

    if (!product) {
      // BUG: Wrong status code - should be 404, not 500
      res.status(500).json({ error: 'Product not found' });
      return;
    }

    res.json(product);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Search products
// BUG: Crashes on special characters in query
router.get('/search', (req, res) => {
  try {
    const { q } = req.query;
    const inventory = loadInventory();

    // BUG: Using unescaped regex causes crash on special chars like "(" or "["
    const regex = new RegExp(q.replace(/[.*+?^${}()|[\]\\]/g, "\\new RegExp(q,"), 'i');
    const results = inventory.products.filter(p =>
      regex.test(p.name) || regex.test(p.category)
    );

    res.json({ results, count: results.length });
  } catch (error) {
    res.status(500).json({ error: `Search failed: ${error.message}` });
  }
});

// Calculate total inventory value
// BUG: Crashes when stock is null or undefined
router.get('/value', (req, res) => {
  try {
    const inventory = loadInventory();

    // BUG: No null check on stock - crashes if stock is null/undefined
    const totalValue = inventory.products.reduce((sum, product) => {
      return sum + (product.price * product.stock);
    }, 0);

    const byCategory = {};
    inventory.products.forEach(p => {
      if (!byCategory[p.category]) {
        byCategory[p.category] = 0;
      }
      // BUG: Same issue - no null check
      byCategory[p.category] += p.price * p.stock;
    });

    res.json({
      totalValue: totalValue.toFixed(2),
      byCategory,
      productCount: inventory.products.length
    });
  } catch (error) {
    res.status(500).json({ error: `Value calculation failed: ${error.message}` });
  }
});

// Update stock
// BUG: Allows negative stock values
router.patch('/products/:id/stock', (req, res) => {
  try {
    const { quantity } = req.body;
    const inventory = loadInventory();
    const productIndex = inventory.products.findIndex(p => p.id === req.params.id);

    if (productIndex === -1) {
      return res.status(404).json({ error: 'Product not found' });
    }

    // BUG: No validation - allows negative stock
    inventory.products[productIndex].stock += quantity;

    // BUG: Doesn't check if resulting stock is negative
    saveInventory(inventory);

    res.json({
      message: 'Stock updated',
      product: inventory.products[productIndex]
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Low stock alert
router.get('/low-stock', (req, res) => {
  try {
    const threshold = parseInt(req.query.threshold) || 25;
    const inventory = loadInventory();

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

export { router as inventoryRoutes };
