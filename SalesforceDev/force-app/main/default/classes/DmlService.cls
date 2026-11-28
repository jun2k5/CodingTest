/**
 * 03편: DML 문과 Database 메서드, 부분 성공, upsert.
 */
public with sharing class DmlService {

    /** 부분 성공: 실패한 행만 빼고 저장하고, 실패 이유를 모아 돌려준다. */
    public static List<String> insertAllowPartial(List<Account> accounts) {
        List<String> report = new List<String>();
        Database.SaveResult[] results = Database.insert(accounts, false);
        for (Integer i = 0; i < results.size(); i++) {
            Database.SaveResult r = results[i];
            if (r.isSuccess()) {
                report.add(i + ': 성공');
            } else {
                Database.Error e = r.getErrors()[0];
                report.add(i + ': 실패 ' + e.getStatusCode() + ' ' + e.getFields());
            }
        }
        return report;
    }

    /** 외부 ID 기준 upsert: 있으면 수정, 없으면 생성(19편 ETL의 기본). */
    public static List<String> upsertByExternalId(List<Account> accounts) {
        List<String> report = new List<String>();
        Database.UpsertResult[] results = Database.upsert(accounts, Account.External_Id__c, false);
        for (Integer i = 0; i < results.size(); i++) {
            Database.UpsertResult r = results[i];
            report.add(accounts[i].External_Id__c + ': '
                + (r.isSuccess() ? (r.isCreated() ? '생성' : '수정') : '실패 ' + r.getErrors()[0].getMessage()));
        }
        return report;
    }
}
