@IsTest
private class OrderEventHandlerTest {

    @IsTest
    static void eventsCreateWonOpportunities() {
        insert new Account(Name = 'EV 고객', External_Id__c = 'C-100');
        Test.startTest();
        List<Database.SaveResult> rs = EventBus.publish(new List<Order_Event__e>{
            new Order_Event__e(Order_Number__c = 'O-1', Amount__c = 1000, Account_External_Id__c = 'C-100'),
            new Order_Event__e(Order_Number__c = 'O-2', Amount__c = 500, Account_External_Id__c = 'C-999')
        });
        Assert.isTrue(rs[0].isSuccess());
        Assert.areEqual(0, [SELECT COUNT() FROM Opportunity], 'deliver 전에는 구독자가 아직 실행 전');
        Test.stopTest(); // 발행된 이벤트를 구독 트리거로 전달한다
        Opportunity o = [SELECT Name, Amount, StageName FROM Opportunity];
        Assert.areEqual('주문 O-1', o.Name);
        Assert.areEqual(1000, o.Amount);
        Integration_Log__c log = [SELECT Status__c, Message__c FROM Integration_Log__c WHERE Source__c = 'OrderEvent'];
        Assert.areEqual('고객 없음: O-2', log.Message__c);
        Assert.areEqual(1000, [SELECT Total_Won_Amount__c FROM Account WHERE External_Id__c = 'C-100'].Total_Won_Amount__c);
    }

    @IsTest
    static void deliverWithoutStopTest() {
        insert new Account(Name = 'EV2', External_Id__c = 'C-200');
        EventBus.publish(new Order_Event__e(Order_Number__c = 'O-9', Amount__c = 1, Account_External_Id__c = 'C-200'));
        Test.getEventBus().deliver();
        Assert.areEqual(1, [SELECT COUNT() FROM Opportunity]);
    }
}
