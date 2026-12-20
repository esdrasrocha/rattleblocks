"""Validate a few synthetic CPF and CNPJ values with the Rattle executable."""
from rattleblocks import __version__, catalog, iter_validate, validate_many

cpfs = ["100.000.987-44", "10000098744", "10000098745", "000.000.000-00", None]
cnpjs = ["12.ABC.345/01DE-35", "12abc34501de35", "11222333000181", "12ABC34501DE36", ""]

assert validate_many("cpf", cpfs) == [True, True, False, False, None]
assert validate_many("cnpj", cnpjs) == [True, True, True, False, False]
# A large input can be checked as a stream, one batch at a time.
assert sum(1 for ok in iter_validate("cpf", (c for c in cpfs * 1000), batch_size=500) if ok) == 2000

for kind, values in (("cpf", cpfs), ("cnpj", cnpjs)):
    policy = catalog()["rules"][kind]["policy"]
    for value, ok in zip(values, validate_many(kind, values)):
        print(f"{policy:16} {value!r:22} {'missing' if ok is None else 'valid' if ok else 'invalid'}")
print(f"RattleBlocks v{__version__} · CPF and CNPJ examples passed")
