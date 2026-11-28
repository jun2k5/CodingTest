@IsTest
private class QueryServiceTest {

    @TestSetup
    static void setup() {
        List<Account> accs = TestDataFactory.accounts('QS', 3, false);
        accs[0].Industry = 'Banking';
        accs[1].Industry = 'Banking';
        accs[2].Industry = 'Retail';
        insert accs;
        TestDataFactory.contacts(accs[0], 2);
        TestDataFactory.contacts(accs[2], 1);
    }

    @IsTest
    static void parentToChildSubquery() {
        List<Account> accs = QueryService.accountsWithContacts('QS');
        Assert.areEqual(3, accs.size());
        Assert.areEqual(2, accs[0].Contacts.size());
        Assert.areEqual(0, accs[1].Contacts.size(), '자식이 없으면 빈 리스트(null 아님)');
    }

    @IsTest
    static void childToParentDotNotation() {
        List<Contact> cons = QueryService.contactsWithAccount('QS');
        Assert.areEqual(3, cons.size());
        Assert.areEqual('Banking', cons[0].Account.Industry);
    }

    @IsTest
    static void aggregateWithHaving() {
        List<AggregateResult> rows = QueryService.countByIndustry('QS');
        Assert.areEqual(1, rows.size());
        Assert.areEqual('Banking', rows[0].get('Industry'));
        Assert.areEqual(2, rows[0].get('cnt'));
    }

    @IsTest
    static void bindVariablesBlockInjection() {
        Assert.areEqual(3, QueryService.searchByName('QS').size());
        // 따옴표를 넣어도 값으로만 쓰이고 쿼리 구조는 바뀌지 않는다.
        Assert.areEqual(0, QueryService.searchByName('x\' OR Name LIKE \'%').size());
    }

    @IsTest
    static void soslNeedsFixedResultsInTests() {
        // 테스트에서 SOSL은 검색 인덱스를 쓰지 않아 항상 빈 결과다. 결과를 직접 정해 준다.
        Assert.areEqual(0, QueryService.searchEverywhere('QS')[0].size());
        Account a = [SELECT Id FROM Account WHERE Name LIKE 'QS%' LIMIT 1];
        Test.setFixedSearchResults(new List<Id>{ a.Id });
        Assert.areEqual(1, QueryService.searchEverywhere('QS')[0].size());
    }
}
