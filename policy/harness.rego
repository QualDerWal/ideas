# Same rules as src/harness/policy/engine.py (PythonPolicyEngine). UNTESTED: no OPA binary
# was available when this was written; run `opa test` / the conformance suite first.
package harness

import rego.v1

default decision := {"effect": "deny", "reasons": ["no rule matched"], "engine": "opa"}

matches(patterns, name) if {
	some p in patterns
	glob.match(p, null, name)
}

deny_reasons contains sprintf("user lacks permission %s", [input.action.name]) if {
	not matches(input.user.permissions, input.action.name)
}

deny_reasons contains sprintf("agent scope excludes %s", [input.action.name]) if {
	input.agent != null
	not matches(input.agent.scope, input.action.name)
}

deny_reasons contains "data class above agent limit" if {
	input.agent != null
	input.action.data_class > input.agent.max_data_class
}

deny_reasons contains "data class above user clearance" if {
	input.action.data_class > input.user.clearance
}

deny_reasons contains "data class may not leave the company boundary" if {
	input.action.external
	input.action.data_class > data.policy.external_max_class
}

decision := {"effect": "deny", "reasons": sort(deny_reasons), "engine": "opa"} if count(deny_reasons) > 0

decision := {"effect": "allow", "reasons": ["read within effective rights"], "engine": "opa"} if {
	count(deny_reasons) == 0
	not input.action.is_write
}

decision := {"effect": "require_approval", "reasons": ["write with untrusted context"], "engine": "opa"} if {
	count(deny_reasons) == 0
	input.action.is_write
	input.tainted
}

decision := {"effect": "allow", "reasons": ["write auto-allowed by data policy"], "engine": "opa"} if {
	count(deny_reasons) == 0
	input.action.is_write
	not input.tainted
	matches(data.policy.write_auto_allow, input.action.name)
	input.action.data_class <= data.policy.auto_allow_max_class
}

decision := {"effect": "require_approval", "reasons": ["write requires approval"], "engine": "opa"} if {
	count(deny_reasons) == 0
	input.action.is_write
	not input.tainted
	not auto_allowed
}

auto_allowed if {
	matches(data.policy.write_auto_allow, input.action.name)
	input.action.data_class <= data.policy.auto_allow_max_class
}
