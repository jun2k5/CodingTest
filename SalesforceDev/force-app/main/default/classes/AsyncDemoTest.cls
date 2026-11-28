@IsTest
private class AsyncDemoTest {

    @IsTest
    static void futureRunsAtStopTest() {
        Account a = TestDataFactory.accounts('FUT', 1, true)[0];
        Test.startTest();
        AsyncDemo.markReviewed(new Set<Id>{ a.Id });
        Assert.isNull([SELECT Rating FROM Account WHERE Id = :a.Id].Rating, 'stopTest 전에는 아직 실행 전');
        Test.stopTest(); // 쌓인 비동기 작업을 여기서 동기로 실행한다
        Assert.areEqual('Warm', [SELECT Rating FROM Account WHERE Id = :a.Id].Rating);
    }

    @IsTest
    static void queueableReturnsJobId() {
        List<Account> accs = TestDataFactory.accounts('QUE', 3, true);
        Test.startTest();
        Id jobId = System.enqueueJob(new AsyncDemo.EnrichJob(accs, false));
        Test.stopTest();
        AsyncApexJob job = [SELECT Status, JobType FROM AsyncApexJob WHERE Id = :jobId];
        Assert.areEqual('Completed', job.Status);
        Assert.areEqual('Queueable', job.JobType);
        for (Account a : [SELECT Description FROM Account WHERE Name LIKE 'QUE%']) {
            Assert.areEqual('Queueable 처리됨', a.Description); // 긴 텍스트는 WHERE에 못 쓰므로 읽어서 비교
        }
    }

    @IsTest
    static void chainingInTestThrows() {
        // 테스트에서는 Queueable을 이어 붙일 수 없다(스택 깊이 1). 이어 붙이면 stopTest에서 AsyncException.
        List<Account> accs = TestDataFactory.accounts('CHN', 2, true);
        Test.startTest();
        System.enqueueJob(new AsyncDemo.EnrichJob(accs, true));
        try {
            Test.stopTest();
            Assert.fail('예외가 나야 한다');
        } catch (AsyncException e) {
            Assert.isNotNull(e.getMessage());
        }
    }

    @IsTest
    static void futureCannotCallFuture() {
        Assert.isFalse(System.isFuture());
        Assert.isFalse(System.isQueueable());
    }
}
