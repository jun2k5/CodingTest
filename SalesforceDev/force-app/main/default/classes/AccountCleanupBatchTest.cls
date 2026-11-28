@IsTest
private class AccountCleanupBatchTest {

    @IsTest
    static void batchFillsRatingAndLogs() {
        TestDataFactory.accounts('BAT', 150, true);
        Test.startTest();
        Id jobId = Database.executeBatch(new AccountCleanupBatch('BAT'), 200);
        Test.stopTest();
        Assert.areEqual(150, [SELECT COUNT() FROM Account WHERE Name LIKE 'BAT%' AND Rating = 'Cold']);
        Integration_Log__c log = [SELECT Record_Count__c, Message__c FROM Integration_Log__c
                                  WHERE Source__c = 'AccountCleanupBatch'];
        Assert.areEqual(150, log.Record_Count__c);
        Assert.areEqual('chunks=1', log.Message__c);
        AsyncApexJob job = [SELECT Status, JobItemsProcessed, TotalJobItems FROM AsyncApexJob WHERE Id = :jobId];
        Assert.areEqual('Completed', job.Status);
    }

    @IsTest
    static void scopeMustCoverTestData() {
        // 테스트에서는 execute가 한 번만 허용된다. 데이터 수 ≤ 범위(scope)로 맞춘다.
        // 30건을 범위 10으로 돌리면 UnexpectedException이 나고, try/catch로도 잡히지 않는다(10편).
        TestDataFactory.accounts('BIG', 30, true);
        Test.startTest();
        Database.executeBatch(new AccountCleanupBatch('BIG'), 30);
        Test.stopTest();
        Assert.areEqual(30, [SELECT COUNT() FROM Account WHERE Name LIKE 'BIG%' AND Rating = 'Cold']);
    }

    @IsTest
    static void schedulerRegistersCron() {
        Test.startTest();
        Id cronId = System.schedule('cleanup-test', '0 0 2 * * ?', new AccountCleanupScheduler('SCH'));
        Test.stopTest();
        CronTrigger ct = [SELECT CronExpression, State FROM CronTrigger WHERE Id = :cronId];
        Assert.areEqual('0 0 2 * * ?', ct.CronExpression);
    }
}
