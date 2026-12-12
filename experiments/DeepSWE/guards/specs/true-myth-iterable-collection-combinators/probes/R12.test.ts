import { maybe, result, task, toolbelt, Maybe, Result, Task, isJustWith, isOkWith, isErrWith, show } from './support';

function check(cond: boolean, msg: string) { if (!cond) throw new Error(msg); }

test('existing Maybe/Result/Task/toolbelt API still behaves as before', async () => {
  check(isJustWith(maybe.map((x: number) => x + 1, Maybe.just(1)), 2), 'maybe.map(f, Just(1)) expected Just(2)');
  check(Maybe.of(null).isNothing === true, 'Maybe.of(null) expected Nothing');
  check(Maybe.just(1).toString() === 'Just(1)', `Maybe.just(1).toString() expected 'Just(1)', got ${Maybe.just(1).toString()}`);
  check(maybe.equals(Maybe.just(1), Maybe.just(1)) === true, 'maybe.equals(Just(1), Just(1)) expected true');
  check(maybe.first([3, 4]).isJust === true, 'maybe.first([3,4]) expected Just');
  check(maybe.find((x: number) => x > 3, [1, 5]).value === 5, 'maybe.find expected Just(5)');
  check(isOkWith(result.map((x: number) => x + 1, Result.ok(1)), 2), 'result.map(f, Ok(1)) expected Ok(2)');
  check(isErrWith(result.mapErr((e: string) => e + '!', Result.err('e')), 'e!'), "result.mapErr expected Err('e!')");
  check(Result.ok(1).toString() === 'Ok(1)', `Result.ok(1).toString() expected 'Ok(1)', got ${Result.ok(1).toString()}`);
  check(Result.ok(1).andThen((x: number) => Result.ok(x + 1)).value === 2, 'Result#andThen expected Ok(2)');
  const all = await task.all([Task.resolve(1), Task.resolve('a')]);
  check(isOkWith(all, [1, 'a']), `task.all([resolve 1, resolve 'a']) expected Ok([1,'a']), got ${show(all)}`);
  const mapped = await task.map((x: number) => x * 2, Task.resolve(4));
  check(isOkWith(mapped, 8), 'task.map expected Ok(8)');
  const awaited = await Task.reject('no');
  check(isErrWith(awaited, 'no'), "await Task.reject('no') expected Err('no')");
  check(isOkWith(toolbelt.fromMaybe('E', Maybe.just(1)), 1), 'toolbelt.fromMaybe expected Ok(1)');
  check(isErrWith(toolbelt.toOkOrErr('E', Maybe.nothing()), 'E'), "toolbelt.toOkOrErr('E', Nothing) expected Err('E')");
  check(toolbelt.transposeResult(Result.ok(Maybe.just(1))).isJust === true, 'toolbelt.transposeResult expected Just(Ok(1))');
  check(JSON.stringify(Maybe.just({ a: 1 })) === JSON.stringify(Maybe.just({ a: 1 })), 'JSON.stringify of equal Justs expected equal');
  check(Array.isArray(Maybe.just([1, 2]).value) && Maybe.just([1, 2]).value.length === 2, 'Just([1,2]).value expected the array');
});
