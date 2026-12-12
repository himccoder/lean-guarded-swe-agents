import { it } from "vitest"
import { endsWithBlankLine, loadSSE, parseSSE, runCase, show, viol } from "./zz_guard_lib.js"

it("R8", { timeout: 200000 }, async () => {
  await runCase("formatMessage", async () => {
    const SSE = await loadSSE()
    const f = SSE.formatMessage
    const chk = (label: string, msg: any, exp: { data: string; event?: string; id?: string; retry?: string }) => {
      const out = f(msg)
      if (typeof out !== "string") viol(`formatMessage(${show(msg)}) expected a string, observed ${typeof out}`)
      const b = parseSSE(out)
      if (!endsWithBlankLine(out) || b.length !== 1) viol(`formatMessage(${show(msg)}) expected one SSE message terminated by a blank line, observed ${JSON.stringify(out)}`)
      const m = b[0]
      if (m.data !== exp.data || m.event !== exp.event || m.id !== exp.id || m.retry !== exp.retry) {
        viol(`formatMessage(${show(msg)}) [${label}] expected fields ${show(exp)}, observed ${show({ data: m.data, event: m.event, id: m.id, retry: m.retry })} from ${JSON.stringify(out)}`)
      }
    }
    chk("data only", { data: "hello" }, { data: "hello" })
    chk("all fields", { data: "x", event: "E", id: "7", retry: 1000 }, { data: "x", event: "E", id: "7", retry: "1000" })
    chk("event only", { data: "y", event: "tick" }, { data: "y", event: "tick" })
    chk("multi-line", { data: "a\nb\nc" }, { data: "a\nb\nc" })
    chk("multi-line with blank line", { data: "a\n\nb" }, { data: "a\n\nb" })
    const multi = f({ data: "a\nb\nc" })
    const dataLines = multi.split(/\r?\n/).filter((l: string) => l.startsWith("data"))
    if (dataLines.length !== 3) viol(`formatMessage({data:"a\\nb\\nc"}) expected 3 'data:' lines, observed ${JSON.stringify(multi)}`)
    const two = f({ data: "1" }) + f({ data: "2", event: "e" })
    if (parseSSE(two).length !== 2) viol(`two concatenated formatMessage outputs expected to parse as 2 messages, observed ${JSON.stringify(two)}`)
  })
  await runCase("formatDataMessage JSON-encodes any value", async () => {
    const SSE = await loadSSE()
    const values: Array<any> = [{ a: 1, b: [1, 2] }, "str", 5, null, true, [1, "x"], "l1\nl2", { s: "two\nlines" }]
    for (const v of values) {
      const out = SSE.formatDataMessage(v)
      if (typeof out !== "string" || !endsWithBlankLine(out)) viol(`formatDataMessage(${show(v)}) expected a string terminated by a blank line, observed ${JSON.stringify(out)}`)
      const b = parseSSE(out)
      let parsed: any
      try { parsed = JSON.parse(b[0]?.data ?? "") } catch { viol(`formatDataMessage(${show(v)}) data is not JSON: ${JSON.stringify(out)}`) }
      if (b.length !== 1 || show(parsed) !== show(v) || b[0].event !== undefined) viol(`formatDataMessage(${show(v)}) expected one message whose data is the JSON of the value (no event), observed ${JSON.stringify(out)}`)
    }
  })
})
