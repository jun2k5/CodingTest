@IsTest
private class AccountChangeHandlerTest {

    @IsTest
    static void updateProducesChangeEvent() {
        Test.enableChangeDataCapture(); // 테스트에서 CDC 이벤트를 만들도록 켠다
        Account a = new Account(Name = 'CDC 고객');
        insert a;
        Test.getEventBus().deliver();
        a.Industry = 'Banking';
        update a;
        Test.getEventBus().deliver();
        List<Integration_Log__c> logs = [SELECT Message__c FROM Integration_Log__c
                                         WHERE Source__c = 'AccountCDC' ORDER BY CreatedDate, Id];
        Assert.areEqual(2, logs.size());
        Assert.isTrue(logs[0].Message__c.startsWith('CREATE'), logs[0].Message__c);
        Assert.isTrue(logs[1].Message__c.startsWith('UPDATE'), logs[1].Message__c);
        Assert.isTrue(logs[1].Message__c.contains('Industry'), logs[1].Message__c);
    }
}
