/**
 * 17편: Apex REST 서비스. 외부 시스템이 고객 목록을 보내면 외부 ID 기준으로 upsert하고 행별 결과를 돌려준다.
 *   POST /services/apexrest/account-sync      본문: {"accounts":[{"externalId":"A-1","name":"…","industry":"…"}]}
 *   GET  /services/apexrest/account-sync/A-1  한 건 조회
 * 표준 REST API로도 upsert할 수 있지만, 입력 형식을 외부 시스템에 맞추고 검증·변환을 한곳에 둘 수 있다.
 */
@RestResource(urlMapping='/account-sync/*')
global with sharing class AccountSyncResource {

    global class AccountIn {
        public String externalId;
        public String name;
        public String industry;
    }

    global class SyncRequest {
        public List<AccountIn> accounts;
    }

    global class RowResult {
        public String externalId;
        public String result; // created | updated | error
        public String message;
        RowResult(String externalId, String result, String message) {
            this.externalId = externalId;
            this.result = result;
            this.message = message;
        }
    }

    public static final Integer MAX_ROWS = 200;

    @HttpPost
    global static List<RowResult> sync() {
        RestResponse res = RestContext.response;
        SyncRequest body;
        try {
            body = (SyncRequest) JSON.deserializeStrict(RestContext.request.requestBody.toString(), SyncRequest.class);
        } catch (JSONException e) {
            res.statusCode = 400;
            return new List<RowResult>{ new RowResult(null, 'error', '본문 형식 오류: ' + e.getMessage().left(120)) };
        }
        if (body.accounts == null || body.accounts.isEmpty() || body.accounts.size() > MAX_ROWS) {
            res.statusCode = 400;
            return new List<RowResult>{ new RowResult(null, 'error', 'accounts는 1~' + MAX_ROWS + '건') };
        }
        List<Account> rows = new List<Account>();
        for (AccountIn a : body.accounts) {
            // 보내지 않은 필드는 null이 된다. 그대로 넣으면 기존 값을 지운다 → 값이 있는 필드만 넣는다.
            Account acc = new Account(External_Id__c = a.externalId);
            if (a.name != null) { acc.Name = a.name; }
            if (a.industry != null) { acc.Industry = a.industry; }
            rows.add(acc);
        }
        Database.UpsertResult[] results = Database.upsert(rows, Account.External_Id__c, false, AccessLevel.USER_MODE);
        List<RowResult> out = new List<RowResult>();
        Boolean anyError = false;
        for (Integer i = 0; i < results.size(); i++) {
            Database.UpsertResult r = results[i];
            if (r.isSuccess()) {
                out.add(new RowResult(rows[i].External_Id__c, r.isCreated() ? 'created' : 'updated', null));
            } else {
                anyError = true;
                out.add(new RowResult(rows[i].External_Id__c, 'error', r.getErrors()[0].getMessage()));
            }
        }
        res.statusCode = anyError ? 207 : 200; // 일부 실패는 207(Multi-Status)
        return out;
    }

    /** 응답 형식. @HttpGet은 Map<String, Object>를 돌려줄 수 없어 클래스로 정의한다. */
    global class AccountOut {
        public String externalId;
        public String name;
        public String industry;
        public String error;
    }

    @HttpGet
    global static AccountOut getOne() {
        String extId = RestContext.request.requestURI.substringAfterLast('/');
        List<Account> found = [SELECT Name, Industry, External_Id__c FROM Account
                               WHERE External_Id__c = :extId WITH USER_MODE LIMIT 1];
        AccountOut out = new AccountOut();
        out.externalId = extId;
        if (found.isEmpty()) {
            RestContext.response.statusCode = 404;
            out.error = 'not found';
            return out;
        }
        out.name = found[0].Name;
        out.industry = found[0].Industry;
        return out;
    }
}
