/**
 * 11편: Order_Event__e 구독. 외부 주문 이벤트를 받아 성사된 영업 기회를 만든다.
 * 고객은 외부 ID(External_Id__c)로 찾고, 없는 고객의 이벤트는 연동 로그에 남긴다.
 */
public with sharing class OrderEventHandler {

    public static void handle(List<Order_Event__e> events) {
        Set<String> extIds = new Set<String>();
        for (Order_Event__e e : events) {
            extIds.add(e.Account_External_Id__c);
        }
        Map<String, Id> accountByExt = new Map<String, Id>();
        for (Account a : [SELECT Id, External_Id__c FROM Account WHERE External_Id__c IN :extIds]) {
            accountByExt.put(a.External_Id__c, a.Id);
        }
        List<Opportunity> opps = new List<Opportunity>();
        List<String> missing = new List<String>();
        for (Order_Event__e e : events) {
            Id accId = accountByExt.get(e.Account_External_Id__c);
            if (accId == null) {
                missing.add(e.Order_Number__c);
                continue;
            }
            opps.add(new Opportunity(
                Name = '주문 ' + e.Order_Number__c,
                AccountId = accId,
                Amount = e.Amount__c,
                StageName = 'Closed Won',
                CloseDate = Date.today()
            ));
        }
        insert opps;
        if (!missing.isEmpty()) {
            insert new Integration_Log__c(
                Source__c = 'OrderEvent',
                Status__c = 'Partial',
                Record_Count__c = missing.size(),
                Message__c = '고객 없음: ' + String.join(missing, ', ')
            );
        }
    }
}
