import { resetContext } from '../../src'
const { probe, fail, eq, sel, chainLogic } = require('./zz_guard_lib')

probe(async () => {
  resetContext({ atomicSelectors: true })
  const { logic } = chainLogic()
  logic.values.shout
  logic.values.nameAge
  logic.actions.setName('Bob')
  logic.values.shout
  logic.values.nameAge
  eq(sel(logic, 'userName').dirtyCause, 'user.name', 'userName.dirtyCause after a change of user.name (raw leaf path, no logic.pathString prefix)')
  eq(sel(logic, 'greeting').dirtyCause, 'selector:userName', 'greeting.dirtyCause after userName changed')
  eq(sel(logic, 'shout').dirtyCause, 'selector:greeting', 'shout.dirtyCause after greeting changed')
  logic.actions.setAge(7)
  logic.values.nameAge
  eq(sel(logic, 'nameAge').dirtyCause, 'user.age', 'nameAge.dirtyCause after a change of user.age only')
})
