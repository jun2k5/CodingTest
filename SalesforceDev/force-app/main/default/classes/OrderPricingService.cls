/**
 * 13편: 주문 금액을 원화로 바꾸는 서비스. 환율 조회는 생성자로 받은 RateProvider에 맡긴다(의존성 주입).
 */
public with sharing class OrderPricingService {
    private final RateProvider rates;

    public OrderPricingService() {
        this(new ExchangeRateClient());
    }

    public OrderPricingService(RateProvider rates) {
        this.rates = rates;
    }

    public Decimal toKrw(Decimal amount, String currencyCode) {
        if (currencyCode == 'KRW') {
            return amount;
        }
        return (amount * rates.rate(currencyCode, 'KRW')).setScale(0, RoundingMode.HALF_UP);
    }
}
