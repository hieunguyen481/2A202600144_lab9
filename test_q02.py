#!/usr/bin/env python3
# Test Q02 - Refund question

from graph import run_graph
import json

print('\n' + '='*70)
print('TEST Q02: Refund Timeline Question')
print('='*70)

question = "Khách hàng có thể yêu cầu hoàn tiền trong bao nhiêu ngày?"

print(f"\nQuestion: {question}\n")

result = run_graph(question)

print(f"Route: {result.get('supervisor_route')}")
print(f"Confidence: {result.get('confidence', 0):.1%}")
print(f"Latency: {result.get('latency_ms')}ms")
print(f"\nRoute Reason:\n{result.get('route_reason')}\n")
print(f"Workers Called: {result.get('workers_called')}")
print(f"Retrieved Sources: {result.get('retrieved_sources')}")
print(f"\nFinal Answer:")
print("-"*70)
print(result.get('final_answer', 'No answer'))
print("-"*70)

# Verify against expected
expected_route = "retrieval_worker"
actual_route = result.get('supervisor_route')

print(f"\n✓ Expected route: {expected_route}")
print(f"✓ Actual route: {actual_route}")
print(f"✓ Status: {'PASS - Routes match!' if actual_route == expected_route else 'FAIL - Route mismatch'}")
print(f"\n✓ Expected sources: ['policy_refund_v4.txt']")
print(f"✓ Actual sources: {result.get('retrieved_sources')}")

print("\n" + "="*70)
