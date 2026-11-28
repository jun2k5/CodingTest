/**
 * 13편: 환율 조회 인터페이스. 서비스는 이 인터페이스에만 기대고, 테스트에서는 Stub으로 바꾼다.
 */
public interface RateProvider {
    Decimal rate(String fromCurrency, String toCurrency);
}
