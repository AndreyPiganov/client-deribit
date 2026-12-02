import { useEffect, useState } from 'react';
import { fetchPrices, formatPrice, formatTimestamp } from './prices';
import type { PriceSnapshot, Ticker } from './prices';

const markets = {
  btc_usd: { name: 'Bitcoin', symbol: '₿', pair: 'BTC / USD' },
  eth_usd: { name: 'Ethereum', symbol: 'Ξ', pair: 'ETH / USD' },
} as const;

const pageSize = 25;

function todayUtc(): string {
  return new Date().toISOString().slice(0, 10);
}

type PriceState =
  | { status: 'loading' }
  | { status: 'error' }
  | { status: 'ready'; snapshot: PriceSnapshot };

export function App() {
  const [ticker, setTicker] = useState<Ticker>('btc_usd');
  const [date, setDate] = useState(todayUtc);
  const [revision, setRevision] = useState(0);
  const [visibleCount, setVisibleCount] = useState(pageSize);
  const [state, setState] = useState<PriceState>({ status: 'loading' });

  useEffect(() => {
    const request = new AbortController();
    fetchPrices(ticker, date, request.signal).then(
      (snapshot) => {
        if (!request.signal.aborted) setState({ status: 'ready', snapshot });
      },
      () => {
        if (!request.signal.aborted) setState({ status: 'error' });
      },
    );
    return () => request.abort();
  }, [ticker, date, revision]);

  const market = markets[ticker];
  const snapshot = state.status === 'ready' ? state.snapshot : null;
  const latest = snapshot?.latest;

  function selectTicker(nextTicker: Ticker) {
    if (nextTicker === ticker) return;
    setState({ status: 'loading' });
    setVisibleCount(pageSize);
    setTicker(nextTicker);
  }

  function selectDate(nextDate: string) {
    if (nextDate === date) return;
    setState({ status: 'loading' });
    setVisibleCount(pageSize);
    setDate(nextDate);
  }

  function refreshPrices() {
    setState({ status: 'loading' });
    setRevision((value) => value + 1);
  }

  return (
    <>
      <header className="site-header">
        <div className="header-inner">
          <a className="wordmark" href="/">Deribit Index</a>
          <a className="docs-link" href="/docs">Документация API</a>
        </div>
      </header>

      <main className="dashboard">
        <div className="page-heading">
          <h1>Индексные цены</h1>
          <div className="market-switch" role="group" aria-label="Валютная пара">
            <button type="button" aria-pressed={ticker === 'btc_usd'} onClick={() => selectTicker('btc_usd')}>BTC / USD</button>
            <button type="button" aria-pressed={ticker === 'eth_usd'} onClick={() => selectTicker('eth_usd')}>ETH / USD</button>
          </div>
        </div>

        <section className="quote" aria-label="Последняя индексная цена" aria-live="polite">
          <div className="market">
            <span className={`market-icon ${ticker}`} aria-hidden="true">{market.symbol}</span>
            <span><strong>{market.name}</strong><small>{market.pair}</small></span>
          </div>
          <div className="quote-metrics">
            <p className="quote-label">Последняя цена</p>
            <p className="quote-price">{latest ? formatPrice(latest.price) : '—'}</p>
            {latest && <p className="quote-time">{formatTimestamp(latest.timestamp)} UTC</p>}
          </div>
        </section>

        <section className="history" aria-labelledby="history-title" aria-busy={state.status === 'loading'}>
          <div className="history-heading">
            <div>
              <h2 id="history-title">История цен</h2>
              {snapshot && <p className="record-count">Записей: {snapshot.history.length}</p>}
            </div>
            <div className="filters">
              <label className="date-filter">
                <span>Дата (UTC)</span>
                <input type="date" value={date} onChange={(event) => selectDate(event.currentTarget.value || todayUtc())} />
              </label>
              <button className="clear-button" type="button" onClick={() => selectDate(date ? '' : todayUtc())}>
                {date ? 'Вся история' : 'Сегодня'}
              </button>
              <button className="refresh-button" type="button" onClick={refreshPrices} disabled={state.status === 'loading'}>Обновить</button>
            </div>
          </div>

          {state.status === 'loading' && <p className="notice" role="status">Загрузка цен…</p>}
          {state.status === 'error' && <p className="notice" role="alert">Не удалось загрузить цены. Попробуйте обновить.</p>}
          {snapshot && snapshot.history.length === 0 && (
            <p className="notice" role="status">
              {date ? 'За выбранную дату записей нет.' : 'Первые цены появятся после минутного сбора.'}
            </p>
          )}
          {snapshot && snapshot.history.length > 0 && (
            <>
              <table>
                <thead><tr><th scope="col">Время замера (UTC)</th><th scope="col">Индексная цена, USD</th></tr></thead>
                <tbody>
                  {snapshot.history.slice(0, visibleCount).map((quote) => (
                    <tr key={quote.timestamp}>
                      <td><time dateTime={new Date(quote.timestamp * 1000).toISOString()}>{formatTimestamp(quote.timestamp)}</time></td>
                      <td>{formatPrice(quote.price)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {snapshot.history.length > visibleCount && (
                <div className="history-footer">
                  <button className="clear-button" type="button" onClick={() => setVisibleCount((count) => count + pageSize)}>Показать ещё</button>
                </div>
              )}
            </>
          )}
        </section>
      </main>
    </>
  );
}
