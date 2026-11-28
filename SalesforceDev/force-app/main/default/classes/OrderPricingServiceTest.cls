/**
 * 13편: Stub API(System.StubProvider)로 의존 객체를 바꿔 끼운다. HTTP를 몰라도 서비스 로직만 테스트한다.
 */
@IsTest
private class OrderPricingServiceTest {

    private class FixedRateStub implements System.StubProvider {
        public Integer calls = 0;
        public List<Object> lastArgs;

        public Object handleMethodCall(Object stubbedObject, String methodName, Type returnType,
                                       List<Type> paramTypes, List<String> paramNames, List<Object> args) {
            calls++;
            lastArgs = args;
            if (methodName == 'rate') {
                return 1300.25;
            }
            return null;
        }
    }

    @IsTest
    static void convertsUsingStubbedProvider() {
        FixedRateStub stub = new FixedRateStub();
        RateProvider provider = (RateProvider) Test.createStub(RateProvider.class, stub);
        OrderPricingService svc = new OrderPricingService(provider);
        Assert.areEqual(130025, svc.toKrw(100, 'USD'));
        Assert.areEqual(1, stub.calls);
        Assert.areEqual(new List<Object>{ 'USD', 'KRW' }, stub.lastArgs);
    }

    @IsTest
    static void krwSkipsProvider() {
        FixedRateStub stub = new FixedRateStub();
        OrderPricingService svc = new OrderPricingService((RateProvider) Test.createStub(RateProvider.class, stub));
        Assert.areEqual(5000, svc.toKrw(5000, 'KRW'));
        Assert.areEqual(0, stub.calls);
    }

    @IsTest
    static void stubCanAlsoReplaceConcreteClass() {
        // 인터페이스뿐 아니라 (가상이 아닌) 일반 클래스도 Stub으로 바꿀 수 있다.
        FixedRateStub stub = new FixedRateStub();
        ExchangeRateClient fake = (ExchangeRateClient) Test.createStub(ExchangeRateClient.class, stub);
        Assert.areEqual(1300.25, fake.rate('JPY', 'KRW'));
    }
}
