"""Run the release with generated values. No network, no customer data."""
from rattleblocks import catalog, validate_many
from rattleblocks import assess_many, Finding
from rattleblocks import score_many, Score

def cnab_demo():
    def line(lot, kind, summary=""):
        return (f"104{lot:04d}{kind}" + " " * 9 + summary).ljust(240)
    return "".join([line(0, 0), line(1, 1), line(1, 3), line(1, 5, "000003"),
                    line(9999, 9, "000001000005")])


if __name__ == "__main__":
    print("Rules available:", ", ".join(catalog()["rules"]))
    for kind, value in {
        "cpf": "10000098744",
        "cnpj": "12.ABC.345/01DE-35",
        "nfe": "41261212ABC34501DE35550010000001231123456789",
        "ibge": "41:4106902",
        "cnab240": cnab_demo(),
        "gtin": "4006381333931",
        "isbn13": "9780306406157",
    }.items():
        assert validate_many(kind, [value, "", None]) == [True, False, None]
        print(kind, "passed")
    assert assess_many([("10000098744", "Demo", "Demo Person", "41:4106902", True)]) == [Finding.NAME_DIFFERS]
    assert score_many([1, 2, 3, 4, 5, 6], [[7, 6, 5, 4, 3, 2, 1]]) == [Score(True, 6, 0, 6, 1)]
    print("bank_pf and mega_sena passed")
    from rattleblocks import allocate_many
    sac, asset = allocate_many([(10000, 0, 3), (10000, 1000, 7)])
    assert list(sac.amounts()) == [3334, 3333, 3333]
    assert sum(asset.amounts()) == 9000
    print("allocation passed")
    from rattleblocks import Blocklist, left_join_rows, password_policy
    assert left_join_rows([(2, 2), (1, 0)]) == [4, 1]
    assert password_policy([(15, False, Blocklist.CLEAR), (16, True, Blocklist.BLOCKED)]) == [True, False]
    print("left_join and password_policy passed")
    from rattleblocks import Difference, reconcile_many
    assert reconcile_many([(2, 23000, 2, 23001)]) == [Difference.CENTS]
    print("reconcile passed")
