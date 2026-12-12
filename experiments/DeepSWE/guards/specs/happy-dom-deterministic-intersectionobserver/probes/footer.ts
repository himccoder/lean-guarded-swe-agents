
it('guard probe', async () => {
	let code = 2;
	let msg = 'probe did not finish';
	try {
		await body();
		code = 0;
		msg = 'ok';
	} catch (e: any) {
		if (e instanceof Violation) {
			code = 1;
			msg = e.message;
		} else if (e instanceof Unev) {
			code = 2;
			msg = e.message;
		} else {
			code = 2;
			msg = 'unexpected error in probe: ' + (e && e.stack ? String(e.stack).split('\n').slice(0, 3).join(' | ') : String(e));
		}
	}
	fs.writeFileSync(process.env.GUARD_RESULT as string, code + '\n' + msg + '\n');
});
