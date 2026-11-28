@IsTest
private class DmlServiceTest {

    @IsTest
    static void partialSuccessKeepsValidRows() {
        List<Account> accs = new List<Account>{
            new Account(Name = 'DML 1'), new Account(), new Account(Name = 'DML 3')
        };
        List<String> report = DmlService.insertAllowPartial(accs);
        Assert.areEqual('0: 성공', report[0]);
        Assert.isTrue(report[1].startsWith('1: 실패 REQUIRED_FIELD_MISSING'), report[1]);
        Assert.areEqual(2, [SELECT COUNT() FROM Account WHERE Name LIKE 'DML%']);
    }

    @IsTest
    static void allOrNoneRollsBackEverything() {
        try {
            insert new List<Account>{ new Account(Name = 'AON 1'), new Account() };
            Assert.fail('예외가 나야 한다');
        } catch (DmlException e) {
            Assert.areEqual(StatusCode.REQUIRED_FIELD_MISSING, e.getDmlType(0));
            Assert.areEqual(1, e.getDmlIndex(0));
        }
        Assert.areEqual(0, [SELECT COUNT() FROM Account WHERE Name LIKE 'AON%']);
    }

    @IsTest
    static void upsertCreatesThenUpdates() {
        List<String> first = DmlService.upsertByExternalId(new List<Account>{
            new Account(Name = 'UP A', External_Id__c = 'EXT-1')
        });
        List<String> second = DmlService.upsertByExternalId(new List<Account>{
            new Account(Name = 'UP A 수정', External_Id__c = 'EXT-1'),
            new Account(Name = 'UP B', External_Id__c = 'EXT-2')
        });
        Assert.areEqual(new List<String>{ 'EXT-1: 생성' }, first);
        Assert.areEqual(new List<String>{ 'EXT-1: 수정', 'EXT-2: 생성' }, second);
        Assert.areEqual('UP A 수정', [SELECT Name FROM Account WHERE External_Id__c = 'EXT-1'].Name);
    }

    @IsTest
    static void savepointRollback() {
        insert new Account(Name = 'SP keep');
        Savepoint sp = Database.setSavepoint();
        insert new Account(Name = 'SP drop');
        Database.rollback(sp);
        Assert.areEqual(1, [SELECT COUNT() FROM Account WHERE Name LIKE 'SP%']);
    }
}
