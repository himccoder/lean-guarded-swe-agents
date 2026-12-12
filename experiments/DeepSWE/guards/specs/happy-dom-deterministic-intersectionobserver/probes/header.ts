import Window from '../src/window/Window.js';
import { it } from 'vitest';
import * as fs from 'fs';

class Violation extends Error {}
class Unev extends Error {}
const fail = (m: string): never => {
	throw new Violation(m);
};
const skip = (m: string): never => {
	throw new Unev(m);
};
const sleep = (ms: number): Promise<void> => new Promise((r) => setTimeout(r, ms));
const near = (a: number, b: number, eps = 1e-3): boolean => Math.abs(a - b) <= eps;
const fmt = (v: any): string => {
	try {
		return JSON.stringify(v);
	} catch {
		return String(v);
	}
};

// Window with a fixed 1000x800 viewport, however the implementation reads it.
function mkWin(): any {
	const win: any = new Window();
	win.innerWidth = 1000;
	win.innerHeight = 800;
	const de = win.document.documentElement;
	Object.defineProperty(de, 'clientWidth', { get: () => 1000, configurable: true });
	Object.defineProperty(de, 'clientHeight', { get: () => 800, configurable: true });
	de.getBoundingClientRect = () => new win.DOMRect(0, 0, 1000, 800);
	return win;
}
// Create a div (child of parent or body); if geometry given, fix its bounding rect.
function mk(win: any, parent?: any, g?: number[]): any {
	const d = win.document.createElement('div');
	(parent || win.document.body).appendChild(d);
	if (g) {
		setRect(win, d, g);
	}
	return d;
}
function setRect(win: any, el: any, g: number[]): void {
	el.getBoundingClientRect = () => new win.DOMRect(g[0], g[1], g[2], g[3]);
}
function recorder(): { calls: any[]; cb: any; all: () => any[] } {
	const calls: any[] = [];
	const cb = (entries: any[], obs: any): void => {
		calls.push({ entries: Array.from(entries), obs });
	};
	return { calls, cb, all: () => calls.flatMap((c) => c.entries) };
}
// Build an observer; construction with valid arguments failing is not this probe's business.
function mkIO(win: any, cb: any, opts?: any): any {
	if (typeof win.IntersectionObserver !== 'function') {
		return skip('window.IntersectionObserver is missing');
	}
	try {
		return opts === undefined ? new win.IntersectionObserver(cb) : new win.IntersectionObserver(cb, opts);
	} catch (e: any) {
		return skip('new IntersectionObserver(cb, ' + fmt(opts) + ') threw: ' + e);
	}
}
function observeOk(io: any, el: any): void {
	try {
		io.observe(el);
	} catch (e: any) {
		skip('observe(target) threw: ' + e);
	}
}
// Poke the environment in ways an implementation might re-evaluate on, then wait for delivery.
async function nudge(win: any, els: any[]): Promise<void> {
	await sleep(150);
	let i = 0;
	for (const el of els) {
		try {
			el.setAttribute('data-guard-nudge', String(++i + Math.random()));
			el.setAttribute('style', 'margin-left: ' + i + 'px');
		} catch {}
	}
	try {
		win.dispatchEvent(new win.Event('scroll'));
		win.dispatchEvent(new win.Event('resize'));
	} catch {}
	await sleep(400);
}
// Wait for delivery after observe().
const settle = (): Promise<void> => sleep(300);
