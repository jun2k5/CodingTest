/**
 * 09편: @future와 Queueable.
 */
public with sharing class AsyncDemo {

    /** @future: 인자는 기본형·기본형 컬렉션만 받는다(sObject 불가). */
    @future
    public static void markReviewed(Set<Id> accountIds) {
        List<Account> updates = new List<Account>();
        for (Id accId : accountIds) {
            updates.add(new Account(Id = accId, Rating = 'Warm'));
        }
        update updates;
    }

    /** Queueable: sObject를 그대로 넘길 수 있고, 작업 ID로 상태를 조회하고, 다음 작업을 이어 붙일 수 있다. */
    public class EnrichJob implements Queueable {
        private final List<Account> accounts;
        private final Boolean chainLog;

        public EnrichJob(List<Account> accounts, Boolean chainLog) {
            this.accounts = accounts;
            this.chainLog = chainLog;
        }

        public void execute(QueueableContext ctx) {
            for (Account a : accounts) {
                a.Description = 'Queueable 처리됨';
            }
            update accounts;
            if (chainLog) {
                System.enqueueJob(new LogJob('EnrichJob', accounts.size()));
            }
        }
    }

    public class LogJob implements Queueable {
        private final String source;
        private final Integer count;

        public LogJob(String source, Integer count) {
            this.source = source;
            this.count = count;
        }

        public void execute(QueueableContext ctx) {
            insert new Integration_Log__c(Source__c = source, Status__c = 'Success', Record_Count__c = count);
        }
    }
}
