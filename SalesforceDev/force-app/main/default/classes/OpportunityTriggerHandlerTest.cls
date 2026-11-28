@IsTest
private class OpportunityTriggerHandlerTest {

    static Decimal total(Id accId) {
        return [SELECT Total_Won_Amount__c FROM Account WHERE Id = :accId].Total_Won_Amount__c;
    }

    @IsTest
    static void wonAmountsAreSummed() {
        Account a = TestDataFactory.accounts('OPP', 1, true)[0];
        TestDataFactory.opportunity(a, 100, 'Closed Won');
        Opportunity open = TestDataFactory.opportunity(a, 50, 'Prospecting');
        Assert.areEqual(100, total(a.Id));

        open.StageName = 'Closed Won';
        update open;
        Assert.areEqual(150, total(a.Id));

        delete open;
        Assert.areEqual(100, total(a.Id));

        undelete open;
        Assert.areEqual(150, total(a.Id));
    }

    @IsTest
    static void bulkInsertUsesFewQueries() {
        List<Account> accs = TestDataFactory.accounts('OPPB', 10, true);
        List<Opportunity> opps = new List<Opportunity>();
        for (Account a : accs) {
            for (Integer i = 0; i < 20; i++) {
                opps.add(new Opportunity(Name = a.Name + i, AccountId = a.Id, Amount = 10,
                                         StageName = 'Closed Won', CloseDate = Date.today()));
            }
        }
        Test.startTest();
        insert opps; // 200건
        Integer queries = Limits.getQueries();
        Test.stopTest();
        Assert.isTrue(queries <= 5, '200건이어도 쿼리 수는 고정: ' + queries);
        Assert.areEqual(200, total(accs[0].Id));
    }
}
