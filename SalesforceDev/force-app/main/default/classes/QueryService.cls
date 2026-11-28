/**
 * 02편: SOQL·SOSL 심화 예제.
 */
public with sharing class QueryService {

    /** 부모 → 자식(하위 쿼리). 관계 이름은 Contacts(복수형). */
    public static List<Account> accountsWithContacts(String namePrefix) {
        String pattern = namePrefix + '%';
        return [
            SELECT Name, (SELECT LastName FROM Contacts ORDER BY LastName)
            FROM Account
            WHERE Name LIKE :pattern
            ORDER BY Name
        ];
    }

    /** 자식 → 부모(점 표기). */
    public static List<Contact> contactsWithAccount(String namePrefix) {
        String pattern = namePrefix + '%';
        return [
            SELECT LastName, Account.Name, Account.Industry
            FROM Contact
            WHERE Account.Name LIKE :pattern
            ORDER BY LastName
        ];
    }

    /** 집계: 업종별 고객 수, 2곳 이상인 업종만(HAVING). */
    public static List<AggregateResult> countByIndustry(String namePrefix) {
        String pattern = namePrefix + '%';
        return [
            SELECT Industry, COUNT(Id) cnt
            FROM Account
            WHERE Name LIKE :pattern AND Industry != null
            GROUP BY Industry
            HAVING COUNT(Id) >= 2
            ORDER BY Industry
        ];
    }

    /** 동적 SOQL은 문자열을 이어 붙이지 않고 바인드 맵을 쓴다(SOQL 인젝션 방지). */
    public static List<Account> searchByName(String userInput) {
        Map<String, Object> binds = new Map<String, Object>{ 'pattern' => '%' + userInput + '%' };
        return Database.queryWithBinds(
            'SELECT Name FROM Account WHERE Name LIKE :pattern ORDER BY Name',
            binds,
            AccessLevel.USER_MODE
        );
    }

    /** SOSL: 여러 객체를 한 번에 텍스트 검색. */
    public static List<List<SObject>> searchEverywhere(String term) {
        return [FIND :term IN NAME FIELDS RETURNING Account(Name), Contact(LastName)];
    }
}
