from app.services.redaction import redact


def test_redacts_common_secrets():
    src = "Authorization: Bearer abc.def.ghi\nAPI_TOKEN=s3cr3t\nDATABASE_URL=postgresql://u:p@h/db\nkey AKIAABCDEFGHIJKLMNOP"
    out, n = redact(src)
    for leaked in ("abc.def.ghi", "s3cr3t", "u:p@h", "AKIAABCDEFGHIJKLMNOP"):
        assert leaked not in out
    assert n >= 4


def test_leaves_clean_text():
    out, n = redact("ERROR 403 Forbidden storage.objects.get")
    assert n == 0 and out.startswith("ERROR 403")
