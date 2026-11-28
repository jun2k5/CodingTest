/**
 * 10편: Batch Apex. 등급(Rating)이 비어 있는 고객에 기본값 Cold를 채운다.
 * (Description 같은 긴 텍스트 필드는 WHERE 조건에 쓸 수 없다.)
 * Database.Stateful로 execute 사이에 처리 건수를 유지하고, finish에서 연동 로그를 남긴다.
 */
public with sharing class AccountCleanupBatch implements Database.Batchable<SObject>, Database.Stateful {
    private final String namePrefix;
    @TestVisible private Integer processed = 0;
    @TestVisible private Integer chunks = 0;

    public AccountCleanupBatch(String namePrefix) {
        this.namePrefix = namePrefix;
    }

    public Database.QueryLocator start(Database.BatchableContext ctx) {
        String pattern = namePrefix + '%';
        return Database.getQueryLocator([
            SELECT Id FROM Account WHERE Name LIKE :pattern AND Rating = null
        ]);
    }

    public void execute(Database.BatchableContext ctx, List<Account> scope) {
        for (Account a : scope) {
            a.Rating = 'Cold';
        }
        update scope;
        processed += scope.size();
        chunks++;
    }

    public void finish(Database.BatchableContext ctx) {
        insert new Integration_Log__c(
            Source__c = 'AccountCleanupBatch',
            Status__c = 'Success',
            Record_Count__c = processed,
            Message__c = 'chunks=' + chunks
        );
    }
}
