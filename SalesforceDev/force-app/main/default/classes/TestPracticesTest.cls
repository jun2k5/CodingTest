/**
 * 12편: Apex 테스트의 기본 규칙을 테스트로 확인한다.
 */
@IsTest
private class TestPracticesTest {

    @TestSetup
    static void setup() {
        // @TestSetup은 클래스당 한 번 실행되고, 각 테스트 메서드는 이 데이터의 복사본에서 시작한다.
        TestDataFactory.accounts('TP', 2, true);
    }

    @IsTest
    static void orgDataIsInvisible() {
        // SeeAllData=false(기본)라서 org에 원래 있던 레코드는 보이지 않는다. @TestSetup 데이터만 보인다.
        Assert.areEqual(2, [SELECT COUNT() FROM Account]);
    }

    @IsTest
    static void eachMethodStartsFromSetupData1() {
        delete [SELECT Id FROM Account];
        Assert.areEqual(0, [SELECT COUNT() FROM Account]);
    }

    @IsTest
    static void eachMethodStartsFromSetupData2() {
        // 앞 메서드가 지웠어도 이 메서드는 다시 2건에서 시작한다.
        Assert.areEqual(2, [SELECT COUNT() FROM Account]);
    }

    @IsTest
    static void startTestGivesFreshLimits() {
        for (Integer i = 0; i < 50; i++) {
            Integer c = [SELECT COUNT() FROM Account];
        }
        Integer before = Limits.getQueries();
        Test.startTest();
        Integer inside = Limits.getQueries(); // startTest 안은 새 한도로 센다
        Test.stopTest();
        Assert.areEqual(50, before);
        Assert.areEqual(0, inside);
    }

    @IsTest
    static void assertClassMessages() {
        Account a = [SELECT Name FROM Account ORDER BY Name LIMIT 1];
        Assert.areEqual('TP 000', a.Name, '이름 형식');
        Assert.isTrue(a.Name.startsWith('TP'));
        Assert.isInstanceOfType(a, Account.class);
        // Assert 실패(AssertException)는 catch로 잡을 수 없다. 잡으려 하면 그대로 테스트가 실패한다(12편).
    }

    @IsTest
    static void runAsChangesUserButNotPermissionsCheckByDefault() {
        User u;
        System.runAs(new User(Id = UserInfo.getUserId())) {
            u = TestDataFactory.minimalUser('tpu');
        }
        System.runAs(u) {
            Assert.areEqual(u.Id, UserInfo.getUserId());
        }
    }
}
