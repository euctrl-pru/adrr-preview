import gzip

from adrr_explorer import columns, files


def test_every_raw_column_documented(month_dir):
    paths = files.month_files(month_dir.parent, "202509")
    for key, path in paths.items():
        header = gzip.open(path, "rt").readline().strip().replace('"', "").split(",")
        assert header == [c.raw for c in columns.DATASETS[key].columns], key


def test_help_texts_present():
    for ds in columns.DATASETS.values():
        assert all(len(c.help) > 10 for c in ds.columns)


def test_terms_present():
    assert set(columns.TERMS) == {"filed_vs_actual", "fir_vs_aua", "airac", "ectrl_id", "flight_level"}
    assert all(t.count(". ") <= 3 for t in columns.TERMS.values())


def test_help_of():
    assert "ZZZ" in columns.help_of("flights", "ac_operator")
