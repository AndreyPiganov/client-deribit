export type Ticker = 'btc_usd' | 'eth_usd';

export interface PriceQuote {
  ticker: Ticker;
  price: string;
  timestamp: number;
}

export interface PriceSnapshot {
  latest: PriceQuote | null;
  history: PriceQuote[];
}

export async function fetchPrices(
  ticker: Ticker,
  date: string,
  signal: AbortSignal,
): Promise<PriceSnapshot> {
  const tickerQuery = new URLSearchParams({ ticker });
  const historyUrl = date
    ? `/prices/by-date?${new URLSearchParams({ ticker, date })}`
    : `/prices?${tickerQuery}`;

  const [latestResponse, historyResponse] = await Promise.all([
    fetch(`/prices/latest?${tickerQuery}`, { signal, cache: 'no-store' }),
    fetch(historyUrl, { signal, cache: 'no-store' }),
  ]);

  if ((!latestResponse.ok && latestResponse.status !== 404) || !historyResponse.ok) {
    throw new Error('Price API is unavailable');
  }

  const [latest, history] = await Promise.all([
    latestResponse.status === 404 ? null : latestResponse.json() as Promise<PriceQuote>,
    historyResponse.json() as Promise<PriceQuote[]>,
  ]);
  return { latest, history };
}

const utcDateTime = new Intl.DateTimeFormat('ru-RU', {
  dateStyle: 'medium',
  timeStyle: 'medium',
  timeZone: 'UTC',
});

export function formatTimestamp(timestamp: number): string {
  return utcDateTime.format(timestamp * 1000);
}

export function formatPrice(price: string): string {
  const [integer, fraction = ''] = price.split('.');
  const grouped = integer.replace(/\B(?=(\d{3})+(?!\d))/g, '\u202f');
  return `${grouped},${fraction.padEnd(2, '0')} $`;
}
