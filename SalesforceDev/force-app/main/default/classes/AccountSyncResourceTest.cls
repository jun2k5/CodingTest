@IsTest
private class AccountSyncResourceTest {

    static List<AccountSyncResource.RowResult> post(String body) {
        RestRequest req = new RestRequest();
        req.requestURI = '/services/apexrest/account-sync';
        req.httpMethod = 'POST';
        req.requestBody = Blob.valueOf(body);
        RestContext.request = req;
        RestContext.response = new RestResponse();
        return AccountSyncResource.sync();
    }

    @IsTest
    static void createsThenUpdates() {
        List<AccountSyncResource.RowResult> r1 = post('{"accounts":[{"externalId":"S-1","name":"동기화 고객","industry":"Retail"}]}');
        Assert.areEqual(200, RestContext.response.statusCode);
        Assert.areEqual('created', r1[0].result);
        List<AccountSyncResource.RowResult> r2 = post('{"accounts":[{"externalId":"S-1","name":"동기화 고객(수정)"}]}');
        Assert.areEqual('updated', r2[0].result);
        // 두 번째 요청에 industry가 없어도 기존 값이 지워지지 않는다.
        Assert.areEqual('Retail', [SELECT Industry FROM Account WHERE External_Id__c = 'S-1'].Industry);
    }

    @IsTest
    static void partialFailureIs207() {
        List<AccountSyncResource.RowResult> r = post('{"accounts":[{"externalId":"S-2","name":"정상"},{"externalId":"S-3"}]}');
        Assert.areEqual(207, RestContext.response.statusCode);
        Assert.areEqual('created', r[0].result);
        Assert.areEqual('error', r[1].result);
    }

    @IsTest
    static void unknownFieldIs400() {
        post('{"accounts":[{"externalId":"S-4","name":"x","phone":"010"}]}');
        Assert.areEqual(400, RestContext.response.statusCode, 'deserializeStrict는 모르는 필드를 거부한다');
    }

    @IsTest
    static void getReturns404WhenMissing() {
        RestRequest req = new RestRequest();
        req.requestURI = '/services/apexrest/account-sync/NOPE';
        req.httpMethod = 'GET';
        RestContext.request = req;
        RestContext.response = new RestResponse();
        AccountSyncResource.AccountOut body = AccountSyncResource.getOne();
        Assert.areEqual(404, RestContext.response.statusCode);
        Assert.areEqual('NOPE', body.externalId);
        Assert.areEqual('not found', body.error);
    }
}
