// 11편: 플랫폼 이벤트 발행. 구독 트리거는 커밋 뒤 비동기로 실행된다.
insert new Account(Name = 'P11 고객', External_Id__c = 'P11-C');
delete [SELECT Id FROM Integration_Log__c WHERE Source__c = 'OrderEvent'];
List<Database.SaveResult> rs = EventBus.publish(new List<Order_Event__e>{
    new Order_Event__e(Order_Number__c = 'P11-O1', Amount__c = 1200, Account_External_Id__c = 'P11-C'),
    new Order_Event__e(Order_Number__c = 'P11-O2', Amount__c = 800, Account_External_Id__c = 'NOPE')
});
System.debug('발행 결과=' + rs[0].isSuccess() + ', ' + rs[1].isSuccess());
System.debug('발행 직후 영업 기회=' + [SELECT COUNT() FROM Opportunity WHERE Name LIKE '주문 P11%']);
