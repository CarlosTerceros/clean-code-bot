/**
 * Item management client for the Example API.
 * Splits auth, item fetching, and price analysis into separate functions
 * so each piece is easy to test and replace independently.
 */

"use strict";

const API_BASE_URL = "http://api.example.com";

/**
 * Authenticate a user and return a bearer token.
 *
 * @param {string} username
 * @param {string} password
 * @returns {Promise<string>} bearer token
 */
async function login(username, password) {
  const response = await fetch(`${API_BASE_URL}/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user: username, pass: password }),
  });

  if (!response.ok) {
    throw new Error(`Login failed: HTTP ${response.status}`);
  }

  const data = await response.json();
  return data.token;
}

/**
 * Fetch all active items from the API.
 *
 * @param {string} token - bearer token from login()
 * @returns {Promise<Array<Object>>} active items only
 */
async function fetchItems(token) {
  const response = await fetch(`${API_BASE_URL}/items`, {
    headers: { Authorization: `Bearer ${token}` },
  });

  if (!response.ok) {
    throw new Error(`Failed to fetch items: HTTP ${response.status}`);
  }

  const items = await response.json();
  return items.filter((item) => item.active === true);
}

/**
 * Compute average price and return items that exceed it.
 *
 * @param {Array<Object>} items
 * @returns {{ average: number, aboveAverage: Array<Object> }}
 */
function analyseItems(items) {
  if (items.length === 0) {
    return { average: 0, aboveAverage: [] };
  }

  const total = items.reduce((sum, item) => sum + item.price, 0);
  const average = total / items.length;
  const aboveAverage = items.filter((item) => item.price > average);

  return { average, aboveAverage };
}

/**
 * Log in, pull items, and print a price report to the console.
 *
 * @param {string} username
 * @param {string} password
 */
async function processAndDisplay(username, password) {
  try {
    const token = await login(username, password);
    const items = await fetchItems(token);
    const { average, aboveAverage } = analyseItems(items);

    console.log(`Average price: ${average.toFixed(2)}`);
    for (const item of aboveAverage) {
      console.log(`${item.name} is above average`);
    }
  } catch (err) {
    console.error(`Error: ${err.message}`);
  }
}

processAndDisplay("admin", "secret123");
