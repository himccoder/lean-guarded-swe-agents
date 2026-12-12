import * as lib from '../src';
import { matchEach } from '../src/index';

describe('matchEach export', () => {
  it('is a named export of the package entry point alongside the existing ones', () => {
    expect(typeof lib.matchEach).toBe('function');
    expect(lib.matchEach).toBe(matchEach);
    expect(typeof lib.match).toBe('function');
    expect(typeof lib.P).toBe('object');
    expect(typeof lib.isMatching).toBe('function');
    expect(typeof lib.NonExhaustiveError).toBe('function');
  });

  it('can be called with or without a value', () => {
    const withValue = matchEach(1 as number);
    const without = matchEach<number, number>();
    for (const m of [withValue, without] as any[]) {
      expect(typeof m.with).toBe('function');
      expect(typeof m.when).toBe('function');
      expect(typeof m.tap).toBe('function');
      expect(typeof m.returnType).toBe('function');
      expect(typeof m.narrow).toBe('function');
    }
    expect(typeof (withValue as any).run).toBe('function');
    expect(typeof (withValue as any).exhaustive).toBe('function');
    expect(typeof (withValue as any).otherwise).toBe('function');
    expect(typeof (without as any).toFunction).toBe('function');
    expect(typeof (without as any).toExhaustiveFunction).toBe('function');
    expect(typeof (without as any).toPartialFunction).toBe('function');
  });
});
