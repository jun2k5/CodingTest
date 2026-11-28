/**
 * 08편: 공유(sharing)와 객체·필드 권한(CRUD·FLS).
 * Integration_Log__c는 조직 기본값이 Private라 소유자(와 상위 권한자)만 볼 수 있다.
 *
 * API 67.0부터 Apex 데이터베이스 작업의 기본값이 사용자 모드(user mode)다.
 * 사용자 모드는 실행 사용자의 객체·필드 권한과 레코드 공유를 모두 적용한다.
 * 그래서 without sharing 클래스라도 접근 모드를 적지 않은 SOQL은 공유 규칙을 따른다.
 * 공유를 넘어야 하는 코드는 WITH SYSTEM_MODE를 명시한다.
 */
public with sharing class SharingDemo {

    public static Integer countDefault() {
        return [SELECT COUNT() FROM Integration_Log__c];
    }

    public without sharing class Elevated {
        /** without sharing이지만 접근 모드를 적지 않았다 → API 67.0+에서는 사용자 모드. */
        public Integer countWithoutSharingDefault() {
            return [SELECT COUNT() FROM Integration_Log__c];
        }

        /** 시스템 모드를 명시하면 클래스의 sharing 키워드(without sharing)가 적용된다. */
        public Integer countWithoutSharingSystemMode() {
            return [SELECT COUNT() FROM Integration_Log__c WITH SYSTEM_MODE];
        }
    }

    /** API 67.0+ 기본(사용자 모드): 권한 없는 필드를 조회하면 예외. */
    public static List<Account> readRatingDefault() {
        return [SELECT Name, Internal_Rating__c FROM Account ORDER BY Name];
    }

    /** 시스템 모드를 명시하면 필드 권한을 검사하지 않는다. */
    public static List<Account> readRatingSystemMode() {
        return [SELECT Name, Internal_Rating__c FROM Account WITH SYSTEM_MODE ORDER BY Name];
    }

    /** stripInaccessible은 권한 없는 필드를 결과에서 지우고 계속 진행한다. */
    public static SObjectAccessDecision readRatingStripped() {
        return Security.stripInaccessible(AccessType.READABLE,
            [SELECT Name, Internal_Rating__c FROM Account WITH SYSTEM_MODE ORDER BY Name]);
    }
}
