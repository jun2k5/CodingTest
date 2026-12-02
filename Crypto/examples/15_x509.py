"""로컬 CA로 인증서 체인을 만들고, 이름·중간 인증서·CA 표시가 틀린 경우 검증이 실패하는 것을 보인다."""
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.verification import PolicyBuilder, Store, VerificationError

from examples.pki import NOW, cert, make_chain


def check(root, leaf, inter, host: str) -> str:
    v = PolicyBuilder().store(Store([root])).time(NOW).build_server_verifier(x509.DNSName(host))
    try:
        chain = v.verify(leaf, inter)
        return "통과: " + " → ".join(c.subject.rfc4514_string() for c in chain)
    except VerificationError as e:
        return "실패: " + str(e).split("\n")[0][:110]


if __name__ == "__main__":
    root, mid, leaf, _, (root_k, mid_k) = make_chain()
    print("SAN:", leaf.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName))
    print("정상          :", check(root, leaf, [mid], "api.local.test"))
    print("다른 이름     :", check(root, leaf, [mid], "admin.local.test"))
    print("중간 인증서 빠짐:", check(root, leaf, [], "api.local.test"))
    fake_mid_k = ec.generate_private_key(ec.SECP256R1())
    fake_mid = cert("Demo Intermediate", fake_mid_k, "Demo Root CA", root_k, ca=False, sans=["x.test"])
    leaf2 = cert("api.local.test", ec.generate_private_key(ec.SECP256R1()), "Demo Intermediate", fake_mid_k,
                 ca=False, sans=["api.local.test"])
    print("CA 아닌 발급자 :", check(root, leaf2, [fake_mid], "api.local.test"))
