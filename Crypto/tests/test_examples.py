"""예제 모듈의 핵심 주장을 확인한다."""
import hashlib
import hmac
import importlib
import os
import sqlite3
import struct

import pytest
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def m(name):
    return importlib.import_module(f"examples.{name}")


def test_01_ctr_is_malleable():
    x = m("01_goals")
    c = x.ctr_encrypt(b"amount=00010")
    assert x.ctr_encrypt(x.flip(c, 7, b"00010", b"99999")) == b"amount=99999"


def test_02_breaks_caesar_and_vigenere():
    x = m("02_classical")
    assert min(range(26), key=lambda k: x.score(x.shift(x.shift(x.TEXT, 11), -k))) == 11
    assert x.break_vigenere(x.vigenere(x.TEXT, "secret")) == "secret"


def test_03_two_time_pad():
    x = m("03_otp_random")
    pad = os.urandom(8)
    assert x.xor(x.xor(b"aaaaaaaa", pad), x.xor(b"bbbbbbbb", pad)) == x.xor(b"aaaaaaaa", b"bbbbbbbb")


@pytest.mark.parametrize("seed", range(5))
def test_04_toy_aes_matches_library(seed):
    x = m("04_aes_toy")
    key, block = os.urandom(16), os.urandom(16)
    e = Cipher(algorithms.AES(key), modes.ECB()).encryptor()
    assert x.encrypt_block(block, key) == e.update(block) + e.finalize()


def test_05_ecb_leaks_pattern():
    x = m("05_modes")
    data = b"A" * 64
    assert len(set(x.blocks(x.run(modes.ECB(), data)))) == 1
    assert len(set(x.blocks(x.run(modes.CBC(x.IV), data)))) == 4


def test_06_padding_oracle_recovers_plaintext():
    x = m("06_padding_oracle")
    token = x.encrypt(b"role=admin;id=7", os.urandom(16))
    plain, _ = x.attack(token, x.server)
    assert plain.startswith(b"role=admin;id=7")


def test_07_aad_and_nonce():
    x = m("07_aead")
    a = AESGCM(x.KEY)
    blob = x.seal(a, b"data", b"user:1")
    assert x.open_(a, blob, b"user:1") == b"data"
    with pytest.raises(InvalidTag):
        x.open_(a, blob, b"user:2")


def test_08_toy_sha256_and_length_extension():
    x = m("08_hash")
    for n in (0, 55, 56, 64, 200):
        d = os.urandom(n)
        assert x.sha256(d) == hashlib.sha256(d).digest()
    secret, msg, extra = b"k" * 10, b"a=1", b"&b=2"
    tag = hashlib.sha256(secret + msg).digest()
    glue = x.pad(len(secret + msg))
    forged = x.sha256(extra, list(struct.unpack(">8I", tag)), len(secret + msg + glue))
    assert forged == hashlib.sha256(secret + msg + glue + extra).digest()


def test_09_hmac_and_timing_guess():
    x = m("09_hmac")
    tag = hmac.new(x.KEY, b"m", hashlib.sha256).digest()
    assert x.my_hmac(x.KEY, b"m") == tag
    assert x.guess_first_bytes(tag, 2) == tag[:2]


def test_10_argon2_store_and_check():
    x = m("10_password_kdf")
    phc = x.store("pw-1")
    assert x.check("pw-1", phc) and not x.check("pw-2", phc)


def test_11_icbrt():
    x = m("11_rsa")
    assert x.icbrt(12345 ** 3) == 12345


def test_12_session_key_deterministic():
    x = m("12_key_exchange")
    assert x.session_key(b"s") == x.session_key(b"s") and len(x.session_key(b"s")) == 32


def test_13_nonce_reuse_recovers_key():
    x = m("13_signatures")
    from examples.ec_toy import G, mul
    d, k = 123456789, 987654321
    s1, s2 = x.sign(d, b"a", k), x.sign(d, b"b", k)
    assert x.verify(mul(d, G), b"a", s1)
    assert x.recover(b"a", s1, b"b", s2) == d


def test_14_rewrap_keeps_data():
    x = m("14_envelope")
    kms = x.LocalKMS()
    r = x.encrypt_record(kms, b"hello")
    kms.rotate()
    r2 = x.rewrap(kms, r)
    assert r2["kid"] == "kek-2" and r2["ct"] == r["ct"] and x.decrypt_record(kms, r2) == b"hello"


def test_15_chain_checks():
    x = m("15_x509")
    root, mid, leaf, _, _ = importlib.import_module("examples.pki").make_chain()
    assert x.check(root, leaf, [mid], "api.local.test").startswith("통과")
    assert x.check(root, leaf, [mid], "evil.test").startswith("실패")
    assert x.check(root, leaf, [], "api.local.test").startswith("실패")


def test_16_tls13_handshake(tmp_path):
    x = m("16_tls13")
    srv, cli = x.contexts(tmp_path, "api.local.test")
    assert x.handshake(srv, cli, "api.local.test").version() == "TLSv1.3"


def test_17_alg_allowlist():
    x = m("17_jose")
    t = x.sign({"sub": "1"})
    assert x.verify(t) == {"sub": "1"}
    with pytest.raises(ValueError):
        x.verify(t[:-2] + ("A" if t[-2] != "A" else "B") + t[-1])
    none = x.b64(b'{"alg":"none"}') + "." + x.b64(b'{"sub":"2"}') + "."
    with pytest.raises(ValueError):
        x.verify(none)


def test_18_blind_index_search():
    x = m("18_db_encryption")
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email_ct BLOB, email_idx INTEGER)")
    db.execute("INSERT INTO users VALUES (1, ?, ?)", (x.enc(1, "A@x.com"), x.blind_index("A@x.com")))
    assert x.find(db, "a@x.com ") == [1] and x.find(db, "b@x.com") == []
    with pytest.raises(InvalidTag):
        x.dec(2, x.enc(1, "A@x.com"))


def test_19_keyring_rotation():
    x = m("19_key_rotation")
    r = x.KeyRing()
    old = r.encrypt(b"v")
    r.add()
    new = r.reencrypt(old)
    del r.keys["k1"]
    assert r.decrypt(new) == b"v"


def test_20_chain_is_one_way():
    x = m("20_ratchet")
    ck1, mk1 = x.chain_step(bytes(32))
    assert ck1 != mk1 and x.chain_step(ck1)[1] != mk1


def test_21_mlkem_roundtrip():
    from cryptography.hazmat.primitives.asymmetric import mlkem
    sk = mlkem.MLKEM768PrivateKey.generate()
    s, ct = sk.public_key().encapsulate()
    assert sk.decapsulate(ct) == s and len(ct) == 1088


def test_22_paillier_and_schnorr():
    x = m("22_fhe_zkp")
    n, sk = x.paillier_keys(256)
    assert x.p_dec(n, sk, x.p_enc(n, 20) * x.p_enc(n, 22) % (n * n)) == 42
    from examples.ec_toy import G, mul
    proof = x.schnorr_prove(77, b"c")
    assert x.schnorr_verify(mul(77, G), b"c", proof) and not x.schnorr_verify(mul(78, G), b"c", proof)


def test_23_checklist():
    x = m("23_checklist")
    assert len(x.scan(x.SAMPLE)) == 9
    assert x.scan("ok = hmac.compare_digest(tag, expected)") == []
