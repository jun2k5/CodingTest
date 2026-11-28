/**
 * 13·16편: 외부 환율 API 호출(callout). 주소와 인증은 Named Credential(Rates_API)에 둔다.
 * 공개 환율 API(open.er-api.com) 형식: GET /v6/latest/USD → {"result":"success","rates":{"KRW":1350.5,...}}
 */
public with sharing class ExchangeRateClient implements RateProvider {

    public class RateException extends Exception {}

    public Decimal rate(String fromCurrency, String toCurrency) {
        HttpRequest req = new HttpRequest();
        req.setEndpoint('callout:Rates_API/v6/latest/' + EncodingUtil.urlEncode(fromCurrency, 'UTF-8'));
        req.setMethod('GET');
        req.setTimeout(10000);
        HttpResponse res = new Http().send(req);
        if (res.getStatusCode() != 200) {
            throw new RateException('환율 API 오류 ' + res.getStatusCode() + ': ' + res.getBody().left(200));
        }
        Map<String, Object> body = (Map<String, Object>) JSON.deserializeUntyped(res.getBody());
        if (body.get('result') != 'success') {
            throw new RateException('환율 API 응답 실패: ' + body.get('error-type'));
        }
        Map<String, Object> rates = (Map<String, Object>) body.get('rates');
        if (!rates.containsKey(toCurrency)) {
            throw new RateException('환율 없음: ' + toCurrency);
        }
        return (Decimal) rates.get(toCurrency);
    }
}
