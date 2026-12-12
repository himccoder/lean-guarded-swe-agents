import { kea, resetContext, useValues, useActions } from '../../src'
import React from 'react'
import { render, act } from '@testing-library/react'
const { probe, fail, eq } = require('./zz_guard_lib')

probe(async () => {
  resetContext({ atomicSelectors: true })
  const logic = kea({
    path: () => ['guard', 'r10'],
    actions: { setName: (name) => ({ name }), setAge: (age) => ({ age }), inc: true },
    reducers: {
      user: [
        { name: 'ann', age: 3 },
        { setName: (s, { name }) => ({ ...s, name }), setAge: (s, { age }) => ({ ...s, age }) },
      ],
      count: [0, { inc: (s) => s + 1 }],
    },
    selectors: ({ selectors }) => ({
      // derived selector that builds a fresh object each time it is evaluated
      userView: [() => [selectors.user], (user) => ({ name: user.name })],
    }),
  })
  const renders = { name: 0, count: 0 }
  const NameView = () => {
    const { userView } = useValues(logic)
    renders.name++
    return <div data-testid="name">{userView.name}</div>
  }
  const CountView = () => {
    const { count } = useValues(logic)
    renders.count++
    return <div data-testid="count">{count}</div>
  }
  let r
  await act(async () => {
    r = render(
      <div>
        <NameView />
        <CountView />
      </div>,
    )
  })
  logic.build()
  const text = (id) => r.getByTestId(id).textContent
  eq([text('name'), text('count')], ['ann', '0'], 'initial rendered text')
  const base = { ...renders }
  const delta = () => [renders.name - base.name, renders.count - base.count]

  await act(async () => {
    logic.actions.setAge(9)
  })
  eq(delta(), [0, 0], 'extra renders of (component reading derived userView from user.name, component reading count) after an update of unrelated user.age')
  await act(async () => {
    logic.actions.inc()
  })
  eq(text('count'), '1', 'rendered count after inc')
  if (renders.name - base.name !== 0) fail(`component reading only derived userView (user.name) re-rendered after an unrelated update of count (${renders.name - base.name} extra renders)`)
  if (renders.count - base.count < 1) fail('component reading count did not re-render after count changed')
  await act(async () => {
    logic.actions.setName('bob')
  })
  eq(text('name'), 'bob', 'rendered name after setName("bob")')
  if (renders.name - base.name < 1) fail('component reading derived userView did not re-render after user.name changed')
})
