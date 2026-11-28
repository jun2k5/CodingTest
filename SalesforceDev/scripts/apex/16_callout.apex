// 16편: Named Credential로 실제 외부 API 호출(값은 실행 시점의 환율)
Decimal r = new ExchangeRateClient().rate('USD', 'KRW');
System.debug('USD→KRW 환율을 받았다: ' + (r > 0));
System.debug('# 실행마다 다름 rate=' + r);
System.debug('100 USD = ' + new OrderPricingService().toKrw(100, 'USD') + ' KRW (실행마다 다름)');
System.debug('callout 수=' + Limits.getCallouts() + '/' + Limits.getLimitCallouts());
try {
    new ExchangeRateClient().rate('USD', 'XYZ');
} catch (ExchangeRateClient.RateException e) {
    System.debug('없는 통화: ' + e.getMessage());
}
