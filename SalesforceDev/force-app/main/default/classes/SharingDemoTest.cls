@IsTest
private class SharingDemoTest {

    @TestSetup
    static void setup() {
        // 관리자(테스트 실행 사용자)가 만든 로그 3건. 조직 기본값이 Private라 남에게는 안 보인다.
        insert new List<Integration_Log__c>{
            new Integration_Log__c(Source__c = 'a'), new Integration_Log__c(Source__c = 'b'),
            new Integration_Log__c(Source__c = 'c')
        };
        insert new Account(Name = 'SEC 고객', Internal_Rating__c = 'A');
        // 사용자·권한 세트(설정 객체)는 일반 데이터와 같은 트랜잭션에서 만들면 MIXED_DML_OPERATION이 난다.
        System.runAs(new User(Id = UserInfo.getUserId())) {
            User u = TestDataFactory.minimalUser('lim');
            // 객체 읽기 권한만 준다. Internal_Rating__c 필드 권한은 주지 않는다.
            TestDataFactory.grantRead(u, new List<String>{ 'Integration_Log__c', 'Account' });
        }
    }

    static User limitedUser() {
        return [SELECT Id FROM User WHERE Alias = 'lim' LIMIT 1];
    }

    @IsTest
    static void sharingDependsOnAccessMode() {
        System.runAs(limitedUser()) {
            Assert.areEqual(0, SharingDemo.countDefault(), 'with sharing + 기본(사용자 모드)');
            Assert.areEqual(0, new SharingDemo.Elevated().countWithoutSharingDefault(),
                            'without sharing이어도 기본이 사용자 모드라 공유가 적용된다(API 67.0+)');
            Assert.areEqual(3, new SharingDemo.Elevated().countWithoutSharingSystemMode(),
                            'without sharing + WITH SYSTEM_MODE');
        }
    }

    @IsTest
    static void fieldLevelSecurity() {
        System.runAs(limitedUser()) {
            try {
                SharingDemo.readRatingDefault();
                Assert.fail('예외가 나야 한다');
            } catch (QueryException e) {
                Assert.isTrue(e.getMessage().contains('Internal_Rating__c'), e.getMessage());
            }
            Assert.areEqual('A', SharingDemo.readRatingSystemMode()[0].Internal_Rating__c);
            SObjectAccessDecision d = SharingDemo.readRatingStripped();
            Account a = (Account) d.getRecords()[0];
            Assert.areEqual('SEC 고객', a.Name);
            Assert.isFalse(a.isSet('Internal_Rating__c'));
            Assert.isTrue(d.getRemovedFields().get('Account').contains('Internal_Rating__c'));
        }
    }

    @IsTest
    static void describeShowsAccess() {
        System.runAs(limitedUser()) {
            Assert.isFalse(Schema.SObjectType.Account.fields.Internal_Rating__c.isAccessible());
            Assert.isTrue(Schema.SObjectType.Account.fields.Name.isAccessible());
        }
    }
}
