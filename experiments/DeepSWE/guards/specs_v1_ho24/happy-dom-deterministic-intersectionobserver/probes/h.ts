import { it } from 'vitest';
import * as fs from 'fs';
import Window from '../src/window/Window.js';

export function mkWindow(w = 200, h = 100): any {
	const window: any = new Window();
	window.innerWidth = w;
	window.innerHeight = h;
	return window;
}
export function rect(x: number, y: number, w: number, h: number): any {
	return { x, y, width: w, height: h, left: x, top: y, right: x + w, bottom: y + h, toJSON() { return this; } };
}
export function place(el: any, r: any): any {
	el.getBoundingClientRect = () => r;
	return el;
}
export function mk(window: any, r: any, parent?: any, tag = 'div'): any {
	const el = window.document.createElement(tag);
	place(el, r);
	(parent || window.document.body).appendChild(el);
	return el;
}
export const wait = (ms = 250) => new Promise((r) => setTimeout(r, ms));
export const close = (a: number, b: number) => Math.abs(a - b) < 1e-6;
export const fmt = (e: any) => e && `{isIntersecting:${e.isIntersecting},ratio:${e.intersectionRatio}}`;

export function guard(id: string, fn: (report: (m: string) => void) => Promise<void>): void {
	it('guard', async () => {
		const out = process.env.GUARD_OUT as string;
		const lines: string[] = [];
		const report = (m: string) => lines.push(m);
		try {
			await fn(report);
		} catch (e: any) {
			report('unexpected exception: ' + (e && e.message ? e.message : String(e)));
		}
		fs.writeFileSync(out + '.fail', lines.join('\n') + (lines.length ? '\n' : ''));
		fs.writeFileSync(out + '.done', 'ok');
	}, 60000);
}

/** Observe targets with given options, wait, return entries from first callback batch(es). */
export async function collect(window: any, targets: any[], opts?: any): Promise<{ batches: any[][]; observer: any }> {
	const batches: any[][] = [];
	const observer = new window.IntersectionObserver((entries: any[]) => batches.push([...entries]), opts);
	for (const t of targets) observer.observe(t);
	await wait();
	return { batches, observer };
}
export const flat = (b: any[][]) => b.flat();
export function entryFor(b: any[][], t: any): any {
	return b.flat().find((e) => e.target === t);
}
