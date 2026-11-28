/**
 * 12편: 테스트 데이터 팩토리. 테스트는 org의 기존 데이터를 보지 않으므로(SeeAllData=false) 필요한 데이터를 여기서 만든다.
 */
@IsTest
public class TestDataFactory {

    public static List<Account> accounts(String prefix, Integer count, Boolean doInsert) {
        List<Account> result = new List<Account>();
        for (Integer i = 0; i < count; i++) {
            result.add(new Account(Name = prefix + ' ' + String.valueOf(i).leftPad(3, '0'),
                                   External_Id__c = prefix + '-' + i));
        }
        if (doInsert) {
            insert result;
        }
        return result;
    }

    public static List<Contact> contacts(Account parent, Integer count) {
        List<Contact> result = new List<Contact>();
        for (Integer i = 0; i < count; i++) {
            result.add(new Contact(LastName = parent.Name + ' 담당자' + i, AccountId = parent.Id));
        }
        insert result;
        return result;
    }

    public static Opportunity opportunity(Account parent, Decimal amount, String stage) {
        Opportunity o = new Opportunity(Name = parent.Name + ' 기회', AccountId = parent.Id, Amount = amount,
                                        StageName = stage, CloseDate = Date.today().addDays(30));
        insert o;
        return o;
    }

    /**
     * 최소 권한 사용자(08편). 프로필 이름은 org 언어에 따라 번역되므로("Standard User" → "표준 사용자")
     * 번역되지 않는 Minimum Access 프로필을 쓰고, 필요한 권한은 권한 세트로 준다.
     */
    public static User minimalUser(String alias) {
        Profile p = [SELECT Id FROM Profile WHERE Name = 'Minimum Access - Salesforce' LIMIT 1];
        String unique = alias + String.valueOf(Crypto.getRandomInteger()).replace('-', '');
        User u = new User(Alias = alias, Email = unique + '@example.com', EmailEncodingKey = 'UTF-8',
                          LastName = alias, LanguageLocaleKey = 'en_US', LocaleSidKey = 'en_US',
                          ProfileId = p.Id, TimeZoneSidKey = 'Asia/Seoul', Username = unique + '@example.com.sfdev');
        insert u;
        return u;
    }

    /** 사용자에게 객체 읽기 권한만 주는 권한 세트를 만들어 할당한다. */
    public static void grantRead(User u, List<String> objectNames) {
        PermissionSet ps = new PermissionSet(Name = 'Read' + String.valueOf(Crypto.getRandomInteger()).replace('-', ''),
                                             Label = 'Read only for test');
        insert ps;
        List<ObjectPermissions> perms = new List<ObjectPermissions>();
        for (String obj : objectNames) {
            perms.add(new ObjectPermissions(ParentId = ps.Id, SobjectType = obj, PermissionsRead = true));
        }
        insert perms;
        insert new PermissionSetAssignment(AssigneeId = u.Id, PermissionSetId = ps.Id);
    }
}
