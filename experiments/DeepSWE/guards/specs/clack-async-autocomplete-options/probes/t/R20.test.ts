// R20 (+R28 loadError timing, ambiguous): maxRetries/retryDelay keep the prompt loading during retries and expose
// attempts via retryCount; retryBackoff linear (default) = constant delay, exponential = delay doubles each attempt.
// loadError stays unset while retries are still pending and is set once they are exhausted.
import { afterEach, test, vi } from 'vitest';
import { controlled, flush, mk, must, tick, useFake } from './h.ts';
afterEach(() => vi.useRealTimers());

async function failAndMeasure(extra: any, retries: number) {
	useFake();
	const c = controlled();
	const { p } = mk({ options: c.fn, maxRetries: retries, retryDelay: 1000, ...extra });
	p.prompt();
	await flush();
	const gaps: number[] = [];
	const counts: any[] = [];
	for (let k = 0; k < retries; k++) {
		must(c.calls.length === k + 1, `attempt ${k + 1} was not started (resolver calls: ${c.calls.length})`);
		const failedAt = Date.now();
		c.calls[k].d.reject(new Error('fail'));
		let waited = 0;
		while (c.calls.length === k + 1 && waited < 20000) {
			await tick(10);
			waited += 10;
			if (c.calls.length === k + 1) {
				must(p.loading === true, `after failure ${k + 1} of ${retries + 1} allowed attempts (maxRetries ${retries}), while waiting for retry ${k + 1}: loading should stay true; got ${p.loading}`);
				must(!p.loadError, `loadError should stay unset while retry ${k + 1} is pending; got ${JSON.stringify(p.loadError)}`);
			}
		}
		must(c.calls.length === k + 2, `maxRetries ${retries}: retry ${k + 1} was not started within 20 s`);
		gaps.push(c.calls[k + 1].t - failedAt);
		must(p.loading === true, `while retry ${k + 1} is in flight: loading should be true; got ${p.loading}`);
		must(!p.loadError, `while retry ${k + 1} is in flight: loadError should be unset; got ${JSON.stringify(p.loadError)}`);
		counts.push(p.retryCount);
	}
	must(counts.every((n) => typeof n === 'number' && n >= 1), `retryCount should be a number >= 1 while retrying; observed ${JSON.stringify(counts)}`);
	for (let i = 1; i < counts.length; i++) must(counts[i] > counts[i - 1], `retryCount should increase with each retry; observed ${JSON.stringify(counts)}`);
	c.calls[retries].d.reject(new Error('fail'));
	await tick(10);
	must(typeof p.loadError === 'string' && p.loadError.length > 0, `after all ${retries} retries failed: loadError should be a non-empty string; got ${JSON.stringify(p.loadError)}`);
	must(!p.loading, `after all retries failed: loading should be false; got ${p.loading}`);
	await tick(30000);
	must(c.calls.length === retries + 1, `maxRetries ${retries}: resolver should be called ${retries + 1} times in total; got ${c.calls.length}`);
	return gaps;
}

test('maxRetries 2, default (linear) backoff: constant delay, loading and retryCount during retries', async () => {
	const g = await failAndMeasure({}, 2);
	must(g.every((x) => x >= 900 && x <= 1100), `retryBackoff default (linear) with retryDelay 1000: every retry should wait ~1000 ms after the failure; observed waits ${JSON.stringify(g)} ms`);
});

test("retryBackoff 'linear' explicit: constant delay", async () => {
	const g = await failAndMeasure({ retryBackoff: 'linear' }, 2);
	must(g.every((x) => x >= 900 && x <= 1100), `retryBackoff 'linear' with retryDelay 1000: every retry should wait ~1000 ms; observed waits ${JSON.stringify(g)} ms`);
});

test("retryBackoff 'exponential': the delay doubles each attempt", async () => {
	const g = await failAndMeasure({ retryBackoff: 'exponential' }, 3);
	must(g[0] >= 900 && g[0] <= 2100, `retryBackoff 'exponential' with retryDelay 1000: first retry should wait about the base delay (1000 ms; 2000 also tolerated); observed ${JSON.stringify(g)} ms`);
	must(g[1] >= g[0] * 1.8 && g[1] <= g[0] * 2.2 && g[2] >= g[1] * 1.8 && g[2] <= g[1] * 2.2, `retryBackoff 'exponential': each retry should wait twice as long as the previous one; observed waits ${JSON.stringify(g)} ms`);
});
