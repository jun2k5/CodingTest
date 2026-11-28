@IsTest
private class AccountTriggerHandlerTest {

    @IsTest
    static void beforeTriggerTrimsName() {
        insert new Account(Name = '   공백 이름   ');
        Assert.areEqual('공백 이름', [SELECT Name FROM Account LIMIT 1].Name);
    }

    @IsTest
    static void addErrorBlocksOnlyBadRows() {
        List<Account> accs = new List<Account>{ new Account(Name = 'ok'), new Account(Name = 'blocked co') };
        Database.SaveResult[] rs = Database.insert(accs, false);
        Assert.isTrue(rs[0].isSuccess());
        Assert.isFalse(rs[1].isSuccess());
        Assert.areEqual('이름에 금지어(blocked)를 쓸 수 없다.', rs[1].getErrors()[0].getMessage());
    }

    @IsTest
    static void recursionGuardRunsOncePerRecord() {
        Account a = new Account(Name = '이전');
        insert a;
        a.Name = '이후';
        update a;
        // 핸들러가 Description을 다시 update → afterUpdate가 2번 실행되고, 두 번째는 바로 빠져나온다.
        Assert.areEqual(2, AccountTriggerHandler.afterUpdateRuns);
        Assert.areEqual('이름 변경: 이전 → 이후', [SELECT Description FROM Account WHERE Id = :a.Id].Description);
    }

    @IsTest
    static void laterUpdateInSameTransactionIsNotSkipped() {
        // 영업 기회 합산이 먼저 Account를 update한 뒤, 같은 트랜잭션에서 이름을 바꿔도 기록되어야 한다.
        Account a = new Account(Name = '전');
        insert a;
        insert new Opportunity(Name = 'o', AccountId = a.Id, Amount = 1, StageName = 'Closed Won', CloseDate = Date.today());
        a.Name = '후';
        update a;
        Assert.areEqual('이름 변경: 전 → 후', [SELECT Description FROM Account WHERE Id = :a.Id].Description);
    }

    @IsTest
    static void bulk200RecordsInOneTransaction() {
        Test.startTest();
        List<Account> accs = TestDataFactory.accounts('BULK', 200, true);
        Test.stopTest();
        Assert.areEqual(200, [SELECT COUNT() FROM Account WHERE Name LIKE 'BULK%']);
    }

    @IsTest
    static void bypassSkipsHandler() {
        TriggerHandler.bypass('AccountTriggerHandler');
        insert new Account(Name = 'blocked but bypassed');
        TriggerHandler.clearBypass('AccountTriggerHandler');
        // 핸들러를 건너뛰었으므로 금지어 검사(addError)가 실행되지 않았다.
        Assert.areEqual(1, [SELECT COUNT() FROM Account WHERE Name LIKE 'blocked%']);
    }
}
