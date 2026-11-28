/**
 * 13편: HttpCalloutMock으로 외부 호출을 흉내 낸다. 테스트에서는 실제 callout을 할 수 없다.
 */
@IsTest
private class ExchangeRateClientTest {

    private class RateMock implements HttpCalloutMock {
        private final Integer status;
        private final String body;
        public HttpRequest lastRequest;

        RateMock(Integer status, String body) {
            this.status = status;
            this.body = body;
        }

        public HttpResponse respond(HttpRequest req) {
            lastRequest = req;
            HttpResponse res = new HttpResponse();
            res.setStatusCode(status);
            res.setHeader('Content-Type', 'application/json');
            res.setBody(body);
            return res;
        }
    }

    @IsTest
    static void parsesRateAndBuildsRequest() {
        RateMock mock = new RateMock(200, '{"result":"success","base_code":"USD","rates":{"KRW":1350.5,"JPY":150.1}}');
        Test.setMock(HttpCalloutMock.class, mock);
        Decimal r = new ExchangeRateClient().rate('USD', 'KRW');
        Assert.areEqual(1350.5, r);
        Assert.areEqual('GET', mock.lastRequest.getMethod());
        Assert.areEqual('callout:Rates_API/v6/latest/USD', mock.lastRequest.getEndpoint());
    }

    @IsTest
    static void non200Throws() {
        Test.setMock(HttpCalloutMock.class, new RateMock(503, '{"error":"busy"}'));
        try {
            new ExchangeRateClient().rate('USD', 'KRW');
            Assert.fail('예외가 나야 한다');
        } catch (ExchangeRateClient.RateException e) {
            Assert.areEqual('환율 API 오류 503: {"error":"busy"}', e.getMessage());
        }
    }

    @IsTest
    static void unknownCurrencyThrows() {
        Test.setMock(HttpCalloutMock.class, new RateMock(200, '{"result":"success","rates":{"JPY":150.1}}'));
        try {
            new ExchangeRateClient().rate('USD', 'KRW');
            Assert.fail('예외가 나야 한다');
        } catch (ExchangeRateClient.RateException e) {
            Assert.areEqual('환율 없음: KRW', e.getMessage());
        }
    }

    @IsTest
    static void withoutMockCalloutFails() {
        // 목을 설정하지 않으면 테스트에서 callout은 예외가 된다. 메시지는 org 언어에 따라 달라 형식만 확인한다.
        Boolean thrown = false;
        try {
            new ExchangeRateClient().rate('USD', 'KRW');
        } catch (Exception e) {
            thrown = true;
        }
        Assert.isTrue(thrown, 'callout 예외가 나야 한다');
    }

    @IsTest
    static void calloutAfterDmlFails() {
        // 커밋되지 않은 DML이 있으면 callout할 수 없다(01편).
        Test.setMock(HttpCalloutMock.class, new RateMock(200, '{"result":"success","rates":{"KRW":1}}'));
        insert new Account(Name = 'before callout');
        try {
            new ExchangeRateClient().rate('USD', 'KRW');
            Assert.fail('예외가 나야 한다');
        } catch (CalloutException e) {
            Assert.isTrue(e.getMessage().contains('uncommitted work pending'), e.getMessage());
        }
    }
}
