from h import *

XML = """<scxml xmlns="http://www.w3.org/2005/07/scxml" version="1.0" initial="s1" datamodel="python">
  <state id="s1">
    <datamodel>
      <data id="count" expr="5"/>
      <data id="label" expr="'hi'"/>
      <data id="items" expr="[1, 2, 3]"/>
      <data id="conf" expr="{'a': 1.5, 'b': None}"/>
      <data id="flag" expr="True"/>
    </datamodel>
    <transition event="go" target="s2"/>
  </state>
  <state id="s2">
    <datamodel><data id="other" expr="7"/></datamodel>
  </state>
</scxml>"""

def main():
    need_data_kw()
    from statemachine.io.scxml.processor import SCXMLProcessor
    p = SCXMLProcessor()
    p.parse_scxml("guard_data", XML)
    cls = list(p.scs.values())[0]
    sm = cls()
    need_method(sm, "get_state_data")
    exp = {"count": 5, "label": "hi", "items": [1, 2, 3], "conf": {"a": 1.5, "b": None}, "flag": True}
    got = sm.get_state_data(sm.s1)
    check(got == exp, "SCXML <state id='s1'> with <datamodel><data id=... expr=.../></datamodel> (Python literals): get_state_data(s1) expected %r, got %r" % (exp, got))
    check(isinstance(got["count"], int) and got["items"] == [1, 2, 3], "SCXML data expr values must be parsed as Python literals (int 5, list [1, 2, 3]); got %r" % (got,))
    sm.send("go")
    got = sm.get_state_data(sm.s2)
    check(got == {"other": 7}, "after event go, get_state_data(s2) expected {'other': 7}, got %r" % (got,))
    check(sm.get_state_data(sm.s1) is None, "after leaving s1, get_state_data(s1) expected None, got %r" % (sm.get_state_data(sm.s1),))

guarded(main)
