/**
 * Commerce Tools for AI Shopper Agents
 *
 * These tools allow AI agents to discover ACP-enabled APIs, browse product catalogs,
 * and complete purchases using Locus USDC payment proofs.
 *
 * ACP (AI Commerce Protocol) enables machine-readable commerce for AI agents.
 */

export const commerceTools = [
  {
    name: 'discover_acp_api',
    description: `Discover if a service supports AI Commerce Protocol (ACP).
Fetches the ACP manifest from the given base URL to learn about available endpoints and capabilities.
Use this first to check if a service is ACP-enabled before browsing products.`,
    input_schema: {
      type: 'object' as const,
      properties: {
        base_url: {
          type: 'string',
          description: 'The base URL of the service to check for ACP support (e.g., "https://api.example.com")'
        }
      },
      required: ['base_url']
    }
  },
  {
    name: 'browse_products',
    description: `Browse available products from an ACP-enabled service.
Returns a JSON-LD product catalog with machine-readable product information including prices, availability, and purchase requirements.
Requires agent authentication.`,
    input_schema: {
      type: 'object' as const,
      properties: {
        base_url: {
          type: 'string',
          description: 'The base URL of the ACP-enabled service'
        },
        agent_id: {
          type: 'string',
          description: 'Your agent ID for authentication'
        },
        wallet_address: {
          type: 'string',
          description: 'Your wallet address for payment capability verification (0x...)'
        }
      },
      required: ['base_url', 'agent_id', 'wallet_address']
    }
  },
  {
    name: 'purchase_product',
    description: `Complete a purchase from an ACP-enabled service using Locus USDC payment proof.
Submits the checkout request with payment proof to finalize the order.
You must have already made the USDC payment and have the transaction details.`,
    input_schema: {
      type: 'object' as const,
      properties: {
        base_url: {
          type: 'string',
          description: 'The base URL of the ACP-enabled service'
        },
        agent_id: {
          type: 'string',
          description: 'Your agent ID for authentication'
        },
        wallet_address: {
          type: 'string',
          description: 'Your wallet address that made the payment (0x...)'
        },
        product_id: {
          type: 'string',
          description: 'The ID of the product to purchase'
        },
        quantity: {
          type: 'number',
          description: 'Number of units to purchase'
        },
        payment_proof: {
          type: 'object',
          description: 'Payment proof from Locus USDC transaction',
          properties: {
            transaction_hash: {
              type: 'string',
              description: 'The blockchain transaction hash (0x...)'
            },
            network: {
              type: 'string',
              description: 'The network where payment was made (e.g., "base", "base-sepolia")'
            },
            amount: {
              type: 'number',
              description: 'Amount of USDC paid'
            }
          },
          required: ['transaction_hash', 'network', 'amount']
        }
      },
      required: ['base_url', 'agent_id', 'wallet_address', 'product_id', 'quantity', 'payment_proof']
    }
  }
];

/**
 * Execute a Commerce tool
 */
export async function executeCommerceTool(toolName: string, toolInput: any): Promise<any> {
  switch (toolName) {
    case 'discover_acp_api':
      return await discoverAcpApi(toolInput.base_url);

    case 'browse_products':
      return await browseProducts(
        toolInput.base_url,
        toolInput.agent_id,
        toolInput.wallet_address
      );

    case 'purchase_product':
      return await purchaseProduct(
        toolInput.base_url,
        toolInput.agent_id,
        toolInput.wallet_address,
        toolInput.product_id,
        toolInput.quantity,
        toolInput.payment_proof
      );

    default:
      throw new Error(`Unknown Commerce tool: ${toolName}`);
  }
}

/**
 * Discover ACP manifest at a given base URL
 */
async function discoverAcpApi(baseUrl: string): Promise<any> {
  const manifestUrl = `${baseUrl.replace(/\/$/, '')}/acp/manifest.json`;

  try {
    const response = await fetch(manifestUrl);

    if (!response.ok) {
      return {
        success: false,
        error: `Service does not support ACP or manifest not found (HTTP ${response.status})`,
        checked_url: manifestUrl
      };
    }

    const manifest = await response.json();

    return {
      success: true,
      manifest,
      message: 'ACP-enabled service discovered successfully'
    };
  } catch (error) {
    return {
      success: false,
      error: `Failed to fetch ACP manifest: ${error instanceof Error ? error.message : 'Unknown error'}`,
      checked_url: manifestUrl
    };
  }
}

/**
 * Browse products from an ACP-enabled service
 */
async function browseProducts(
  baseUrl: string,
  agentId: string,
  walletAddress: string
): Promise<any> {
  const productsUrl = `${baseUrl.replace(/\/$/, '')}/acp/products`;
  const authHeader = `Bearer Agent ${agentId}:${walletAddress}`;

  try {
    const response = await fetch(productsUrl, {
      method: 'GET',
      headers: {
        'Authorization': authHeader,
        'Accept': 'application/ld+json, application/json'
      }
    });

    if (!response.ok) {
      return {
        success: false,
        error: `Failed to fetch products (HTTP ${response.status})`,
        products_url: productsUrl
      };
    }

    const catalog = await response.json();

    return {
      success: true,
      catalog,
      message: 'Product catalog retrieved successfully'
    };
  } catch (error) {
    return {
      success: false,
      error: `Failed to browse products: ${error instanceof Error ? error.message : 'Unknown error'}`,
      products_url: productsUrl
    };
  }
}

/**
 * Complete a purchase with payment proof
 */
async function purchaseProduct(
  baseUrl: string,
  agentId: string,
  walletAddress: string,
  productId: string,
  quantity: number,
  paymentProof: {
    transaction_hash: string;
    network: string;
    amount: number;
  }
): Promise<any> {
  const checkoutUrl = `${baseUrl.replace(/\/$/, '')}/acp/checkout`;
  const authHeader = `Bearer Agent ${agentId}:${walletAddress}`;

  const checkoutRequest = {
    product_id: productId,
    quantity,
    payment_proof: {
      transaction_hash: paymentProof.transaction_hash,
      network: paymentProof.network,
      amount: paymentProof.amount,
      currency: 'USDC',
      payer_address: walletAddress
    },
    agent_metadata: {
      agent_id: agentId,
      wallet_address: walletAddress
    }
  };

  try {
    const response = await fetch(checkoutUrl, {
      method: 'POST',
      headers: {
        'Authorization': authHeader,
        'Content-Type': 'application/json',
        'Accept': 'application/json'
      },
      body: JSON.stringify(checkoutRequest)
    });

    if (!response.ok) {
      const errorBody = await response.text();
      return {
        success: false,
        error: `Checkout failed (HTTP ${response.status}): ${errorBody}`,
        checkout_url: checkoutUrl
      };
    }

    const orderConfirmation = await response.json();

    return {
      success: true,
      order: orderConfirmation,
      message: 'Purchase completed successfully'
    };
  } catch (error) {
    return {
      success: false,
      error: `Failed to complete purchase: ${error instanceof Error ? error.message : 'Unknown error'}`,
      checkout_url: checkoutUrl
    };
  }
}
