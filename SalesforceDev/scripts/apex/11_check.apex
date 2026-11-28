// 11편: 몇 초 뒤 구독 결과 확인
for (Opportunity o : [SELECT Name, Amount, StageName, Account.Name FROM Opportunity WHERE Name LIKE '주문 P11%']) {
    System.debug('영업 기회 ' + o.Name + ' ' + o.Amount + ' ' + o.StageName + ' → ' + o.Account.Name);
}
for (Integration_Log__c l : [SELECT Status__c, Message__c FROM Integration_Log__c WHERE Source__c = 'OrderEvent']) {
    System.debug('연동 로그 ' + l.Status__c + ' ' + l.Message__c);
}
System.debug('고객 성사 합계=' + [SELECT Total_Won_Amount__c FROM Account WHERE External_Id__c = 'P11-C'].Total_Won_Amount__c);
delete [SELECT Id FROM Opportunity WHERE Account.External_Id__c = 'P11-C'];
delete [SELECT Id FROM Account WHERE External_Id__c = 'P11-C'];
