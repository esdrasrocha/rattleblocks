"""Three independent checks on one synthetic delivery. Run after installing the wheel."""
from rattleblocks import Pipeline

plan = Pipeline(
    documents={"person": "cpf", "firm": "cnpj"},
    join_key="customer",
    partition="day",
    cents="cents",
)
source = [
    dict(day="Mon", cents=15000, customer="A", person="10000098744", firm="12.ABC.345/01DE-35"),
    dict(day="Tue", cents=8000, customer="B", person="01234567890", firm="11222333000181"),
]
reference = [{"customer": "A"}, {"customer": "B"}]
target = [{"day": "Mon", "cents": 14999}, {"day": "Tue", "cents": 8001}]

if __name__ == "__main__":
    report = plan.run(source, target, reference)
    assert sum(r["cents"] for r in source) == sum(r["cents"] for r in target) == 23000
    assert not report.passed and len(report.mismatches) == 2
    print("Same total of 23,000 cents, two misallocated partitions")
    for m in report.mismatches:
        print(m.partition, m.reason.name, m.target_cents - m.source_cents)
    fixed = [{"day": r["day"], "cents": r["cents"]} for r in source]
    assert plan.run(source, fixed, reference).passed
    print("Corrected delivery passed")
