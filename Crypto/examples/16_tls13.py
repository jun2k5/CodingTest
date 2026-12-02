"""메모리 안에서 TLS 핸드셰이크를 돌려 TLS 1.3과 1.2의 협상 결과를 비교하고, 이름이 틀린 인증서를 확인한다."""
import ssl
import tempfile
from pathlib import Path

from cryptography.hazmat.primitives import serialization

from examples.pki import make_chain


def contexts(tmp: Path, host_in_cert: str):
    root, mid, leaf, leaf_k, _ = make_chain((host_in_cert,))
    pem = lambda c: c.public_bytes(serialization.Encoding.PEM)
    (tmp / "chain.pem").write_bytes(pem(leaf) + pem(mid))
    (tmp / "key.pem").write_bytes(leaf_k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                       serialization.NoEncryption()))
    (tmp / "root.pem").write_bytes(pem(root))
    srv = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    srv.load_cert_chain(tmp / "chain.pem", tmp / "key.pem")
    cli = ssl.create_default_context(cafile=tmp / "root.pem")
    return srv, cli


def handshake(srv: ssl.SSLContext, cli: ssl.SSLContext, host: str):
    bios = [ssl.MemoryBIO() for _ in range(4)]
    s = srv.wrap_bio(bios[0], bios[1], server_side=True)
    c = cli.wrap_bio(bios[2], bios[3], server_hostname=host)
    for _ in range(10):
        for side in (c, s):
            try:
                side.do_handshake()
            except ssl.SSLWantReadError:
                pass
        bios[0].write(bios[3].read())
        bios[2].write(bios[1].read())
        if c.version() and s.version():
            break
    return c


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        srv, cli = contexts(Path(d), "api.local.test")
        c = handshake(srv, cli, "api.local.test")
        name, version, bits = c.cipher()
        print("협상 버전:", c.version(), "| 스위트:", name, f"({bits}비트)")
        try:
            handshake(srv, cli, "admin.local.test")
        except ssl.SSLCertVerificationError as e:
            print("다른 이름으로 접속:", e.verify_message)
        cli.maximum_version = ssl.TLSVersion.TLSv1_2  # 비교: 클라이언트가 TLS 1.2까지만 지원
        c = handshake(srv, cli, "api.local.test")
        print("TLS 1.2로 낮춘 경우:", c.version(), "| 스위트:", c.cipher()[0], "(키 교환·서명 방식이 이름에 들어 있다)")
    print("OpenSSL:", ssl.OPENSSL_VERSION)
