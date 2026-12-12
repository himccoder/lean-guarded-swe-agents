// Guard harness (copied in-tree as test/zz_guard_<pid>.test.ts by run.sh). Writes violations to $GUARD_RESULT.
import { it } from 'vitest';
import * as FS from 'fs';
import { ReadableStream } from 'stream/web';
import Window from '../src/window/Window.js';
import Browser from '../src/browser/Browser.js';
import * as PropertySymbol from '../src/PropertySymbol.js';

const SCENARIO = process.env.GUARD_SCENARIO || '';
const ARG = process.env.GUARD_ARG || '';
const OUT = process.env.GUARD_RESULT || '/tmp/guard_result.txt';
const sleep = (ms: number): Promise<void> => new Promise((r) => setTimeout(r, ms));
const enc = new TextEncoder();

type Mode = 'happyDOM.close' | 'page.close' | 'browser.close' | 'navigate';
const MODES: Mode[] = ['happyDOM.close', 'page.close', 'browser.close', 'navigate'];

function makeEnv(mode: Mode): { window: any; shutdown: () => Promise<void> } {
	if (mode === 'happyDOM.close') {
		const window: any = new Window();
		return { window, shutdown: () => window.happyDOM.close() };
	}
	const browser: any = new Browser();
	const page: any = browser.newPage();
	const window = page.mainFrame.window;
	if (mode === 'page.close') {
		return { window, shutdown: () => page.close() };
	}
	if (mode === 'browser.close') {
		return { window, shutdown: () => browser.close() };
	}
	return { window, shutdown: async () => { await page.goto('about:blank'); } };
}

async function settle(p: Promise<any>, ms = 2000): Promise<{ s: 'pending' | 'ok' | 'err'; v?: any }> {
	let res: any = { s: 'pending' };
	p.then(
		(v) => (res = { s: 'ok', v }),
		(e) => (res = { s: 'err', v: e })
	);
	const start = Date.now();
	while (res.s === 'pending' && Date.now() - start < ms) {
		await sleep(10);
	}
	return res;
}

function isAbort(window: any, e: any): boolean {
	if (!e || e.name !== 'AbortError') return false;
	return (
		e instanceof window.DOMException ||
		e instanceof (<any>globalThis).DOMException ||
		e?.constructor?.name === 'DOMException'
	);
}

function describeErr(e: any): string {
	return e ? `${e.constructor?.name}:${e.name}:${String(e.message).slice(0, 60)}` : String(e);
}

function multipartBody(): { ct: string; parts: Uint8Array[] } {
	const b = '----guardB';
	const head = `--${b}\r\nContent-Disposition: form-data; name="a"\r\n\r\nvalue-a\r\n--${b}\r\nContent-Disposition: form-data; name="b"\r\n\r\n`;
	const tail = `value-b\r\n--${b}--\r\n`;
	return { ct: `multipart/form-data; boundary=${b}`, parts: [enc.encode(head), enc.encode(tail)] };
}

// Creates a pending (never-completing) body read. kind: Response|Request; method: text|json|arrayBuffer|blob|buffer|formData
function startRead(window: any, kind: string, method: string, partial: boolean): Promise<any> {
	let controller: any;
	const stream = new ReadableStream({
		start(c) {
			controller = c;
			if (method === 'formData') {
				const mp = multipartBody();
				if (partial) c.enqueue(mp.parts[0]);
			} else if (partial) {
				c.enqueue(enc.encode('{"partial":'));
			}
		}
	});
	let obj: any;
	if (method === 'formData') {
		const headers = { 'Content-Type': multipartBody().ct };
		if (kind === 'Response') {
			obj = new window.Response(stream, { headers });
		} else {
			// A Request only knows it is multipart when built from a FormData body: swap in a pending stream.
			const fd = new window.FormData();
			fd.append('a', 'value-a');
			obj = new window.Request('https://example.com/', { method: 'POST', body: fd });
			(<any>obj)[PropertySymbol.buffer] = null;
			(<any>obj)[PropertySymbol.body] = stream;
		}
	} else {
		obj =
			kind === 'Response'
				? new window.Response(stream)
				: new window.Request('https://example.com/', { method: 'POST', body: stream, duplex: 'half' });
	}
	return obj[method]();
}

async function abortScenario(modes: Mode[], methods: string[], kinds: string[]): Promise<string[]> {
	const violations: string[] = [];
	for (const mode of modes) {
		let env: { window: any; shutdown: () => Promise<void> };
		try {
			env = makeEnv(mode);
		} catch (e) {
			throw e;
		}
		const reads: { label: string; p: Promise<any> }[] = [];
		for (const kind of kinds) {
			for (const method of methods) {
				for (const partial of [false, true]) {
					const label = `${kind}.${method}() ${partial ? 'after first chunk' : 'before any chunk'}`;
					reads.push({ label, p: startRead(env.window, kind, method, partial) });
				}
			}
		}
		const settled = reads.map((r) => settle(r.p, 3000));
		await sleep(30);
		const shut = settle(env.shutdown(), 20000);
		const sres = await shut;
		if (sres.s === 'err') {
			throw new Error(`shutdown via ${mode} threw ${describeErr(sres.v)}`);
		}
		const results = await Promise.all(settled);
		const bad: string[] = [];
		results.forEach((r, i) => {
			if (r.s === 'pending') bad.push(`${reads[i].label} stayed pending`);
			else if (r.s === 'ok') bad.push(`${reads[i].label} resolved instead of rejecting`);
			else if (!isAbort(env.window, r.v)) bad.push(`${reads[i].label} rejected with ${describeErr(r.v)}`);
		});
		if (bad.length) {
			violations.push(
				`After ${mode} with ${reads.length} body reads in flight, expected every read to reject with a DOMException named AbortError; ${bad.length} did not: ` +
					bad.slice(0, 3).join('; ')
			);
		}
	}
	return violations;
}

async function successScenario(): Promise<string[]> {
	const violations: string[] = [];
	const window: any = new Window();
	const chunked = (chunks: Uint8Array[], delay: number): ReadableStream =>
		new ReadableStream({
			async start(c) {
				for (const ch of chunks) {
					await sleep(delay);
					c.enqueue(ch);
				}
				c.close();
			}
		});
	for (const kind of ['Response', 'Request']) {
		const mk = (body: any, headers?: any): any =>
			kind === 'Response'
				? new window.Response(body, { headers })
				: new window.Request('https://example.com/', { method: 'POST', body, headers, duplex: 'half' });
		const checks: [string, () => Promise<any>, (v: any) => boolean][] = [
			['text()', () => mk(chunked([enc.encode('he'), enc.encode('llo')], 15)).text(), (v) => v === 'hello'],
			['json()', () => mk(chunked([enc.encode('{"a":'), enc.encode('1}')], 15)).json(), (v) => v && v.a === 1],
			[
				'arrayBuffer()',
				() => mk(chunked([enc.encode('ab'), enc.encode('cd')], 15)).arrayBuffer(),
				(v) => Buffer.from(v).toString() === 'abcd'
			],
			[
				'blob()',
				async () => (await mk(chunked([enc.encode('xy'), enc.encode('z')], 15)).blob()).text(),
				(v) => v === 'xyz'
			],
			[
				'formData() multipart',
				() => {
					if (kind === 'Request') {
						const fd = new window.FormData();
						fd.append('a', 'value-a');
						fd.append('b', 'value-b');
						return new window.Request('https://example.com/', { method: 'POST', body: fd }).formData();
					}
					const mp = multipartBody();
					return mk(chunked(mp.parts, 15), { 'Content-Type': mp.ct }).formData();
				},
				(v) => v && v.get('a') === 'value-a' && v.get('b') === 'value-b'
			],
			[
				'formData() urlencoded',
				() =>
					(kind === 'Request'
						? new window.Request('https://example.com/', { method: 'POST', body: new URLSearchParams('a=1&b=2') })
						: mk('a=1&b=2', { 'Content-Type': 'application/x-www-form-urlencoded' })
					).formData(),
				(v) => v && v.get('a') === '1' && v.get('b') === '2'
			],
			['text() buffered', () => mk('plain').text(), (v) => v === 'plain']
		];
		for (const [label, fn, ok] of checks) {
			const r = await settle(fn(), 5000);
			if (r.s !== 'ok' || !ok(r.v)) {
				violations.push(
					`${kind}.${label} on a live window: expected the normal successful result, got ${r.s}${r.s === 'err' ? ' ' + describeErr(r.v) : r.s === 'ok' ? ' with unexpected value' : ''}`
				);
			}
		}
	}
	// In-flight read tracked by waitUntilComplete
	const resp = new window.Response(chunked([enc.encode('slow'), enc.encode('ly')], 40));
	const pr = resp.text();
	const w = await settle(window.happyDOM.waitUntilComplete(), 5000);
	const rr = await settle(pr, 2000);
	if (w.s !== 'ok' || rr.s !== 'ok' || rr.v !== 'slowly') {
		violations.push(
			`window.happyDOM.waitUntilComplete() with a slow Response.text() in flight: expected both to complete with "slowly", got wait=${w.s}, text=${rr.s}:${rr.s === 'ok' ? rr.v : describeErr(rr.v)}`
		);
	}
	await window.happyDOM.close();
	return violations;
}

async function bufferedScenario(): Promise<string[]> {
	const violations: string[] = [];
	for (const mode of MODES) {
		const { window, shutdown } = makeEnv(mode);
		// construct responses BEFORE shutdown, read AFTER
		const objs: any[] = [
			new window.Response('hello world'),
			new window.Response('{"k":[1,2]}'),
			new window.Response(Buffer.from('abc')),
			new window.Response('blobtext'),
			new window.Response('bufbody')
		];
		const fns: [string, (r: any) => Promise<any>, (v: any) => boolean][] = [
			['text()', (r) => r.text(), (v) => v === 'hello world'],
			['json()', (r) => r.json(), (v) => v && v.k && v.k.length === 2],
			['arrayBuffer()', (r) => r.arrayBuffer(), (v) => Buffer.from(v).toString() === 'abc'],
			['blob()', (r) => r.blob(), (v) => v && v.size === 8],
			['buffer()', (r) => r.buffer(), (v) => Buffer.from(v).toString() === 'bufbody']
		];
		await settle(shutdown(), 20000);
		for (let i = 0; i < fns.length; i++) {
			const r = await settle(fns[i][1](objs[i]), 3000);
			if (r.s !== 'ok' || !fns[i][2](r.v)) {
				violations.push(
					`After ${mode}, a fully buffered Response (constructed from a string/Buffer before shutdown) .${fns[i][0]} should still return its body, got ${r.s}${r.s === 'err' ? ' ' + describeErr(r.v) : ' with wrong/empty content'}`
				);
			}
		}
	}
	return violations;
}

async function timerScenario(): Promise<string[]> {
	const violations: string[] = [];
	for (const mode of MODES) {
		const { window, shutdown } = makeEnv(mode);
		const fired: string[] = [];
		window.setTimeout(() => fired.push('setTimeout(0)'), 0);
		window.setTimeout(() => fired.push('setTimeout(40)'), 40);
		window.setTimeout(() => fired.push('setTimeout(5)'), 5);
		const iv = window.setInterval(() => fired.push('setInterval(10)'), 10);
		void iv;
		window.requestAnimationFrame(() => fired.push('requestAnimationFrame'));
		await settle(shutdown(), 20000);
		// Scheduling on the discarded window after shutdown must not run either.
		try {
			window.setTimeout(() => fired.push('setTimeout after shutdown'), 5);
			window.requestAnimationFrame(() => fired.push('requestAnimationFrame after shutdown'));
		} catch (e) {
			// throwing is not a violation of this requirement
		}
		await sleep(250);
		if (fired.length) {
			violations.push(
				`After ${mode}, timers/animation frames scheduled on the discarded window must be cleared, but these callbacks still fired: ${Array.from(new Set(fired)).join(', ')}`
			);
		}
	}
	return violations;
}

async function liveTimerScenario(): Promise<string[]> {
	const violations: string[] = [];
	const window: any = new Window();
	const fired: string[] = [];
	window.setTimeout(() => fired.push('t0'), 0);
	window.setTimeout(() => fired.push('t20'), 20);
	window.requestAnimationFrame(() => fired.push('raf'));
	let n = 0;
	const iv = window.setInterval(() => {
		n++;
		if (n === 2) window.clearInterval(iv);
	}, 10);
	await sleep(150);
	for (const k of ['t0', 't20', 'raf']) if (!fired.includes(k)) violations.push(`live window: ${k} callback did not fire`);
	if (n !== 2) violations.push(`live window: setInterval ran ${n} times, expected 2`);
	// navigation: timers of the NEW window must still work
	const browser: any = new Browser();
	const page: any = browser.newPage();
	await page.goto('about:blank');
	const f2: string[] = [];
	page.mainFrame.window.setTimeout(() => f2.push('t'), 10);
	page.mainFrame.window.requestAnimationFrame(() => f2.push('raf'));
	await sleep(150);
	if (f2.length !== 2) violations.push(`after navigation, timers on the new window fired [${f2.join(',')}], expected both setTimeout and requestAnimationFrame`);
	await browser.close();
	await window.happyDOM.close();
	return violations;
}

it('guard scenario', async () => {
	let violations: string[] = [];
	try {
		if (SCENARIO === 'abort') {
			const methods = ARG.split(':')[2] ? ARG.split(':')[2].split(',') : ['text', 'json', 'arrayBuffer', 'blob'];
			violations = await abortScenario([<Mode>ARG.split(':')[0]], methods, ARG.split(':')[1].split(','));
		} else if (SCENARIO === 'abortAllModes') {
			violations = await abortScenario(MODES, ['formData'], ['Response', 'Request']);
		} else if (SCENARIO === 'success') violations = await successScenario();
		else if (SCENARIO === 'buffered') violations = await bufferedScenario();
		else if (SCENARIO === 'timers') violations = await timerScenario();
		else if (SCENARIO === 'liveTimers') violations = await liveTimerScenario();
		else throw new Error('unknown scenario ' + SCENARIO);
	} catch (e: any) {
		FS.writeFileSync(OUT + '.error', String(e && e.stack ? e.stack : e));
		return;
	}
	FS.writeFileSync(OUT, violations.join('\n'));
}, 120000);
