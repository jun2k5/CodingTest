// 07편: addError, DmlException, 사용자 정의 예외
try {
    insert new Account(Name = 'blocked 상사');
} catch (DmlException e) {
    System.debug('DmlException 유형=' + e.getDmlType(0) + ' 필드=' + e.getDmlFieldNames(0));
    System.debug('메시지=' + e.getDmlMessage(0));
}
Database.SaveResult[] rs = Database.insert(new List<Account>{ new Account(Name = 'E7 정상'), new Account(Name = 'blocked 둘') }, false);
System.debug('부분 성공: ' + rs[0].isSuccess() + ', ' + rs[1].isSuccess() + ' / ' + rs[1].getErrors()[0].getMessage());
try {
    throw new OrderValidationException('주문 금액은 0보다 커야 한다');
} catch (OrderValidationException e) {
    System.debug('사용자 정의 예외: ' + e.getTypeName() + ' / ' + e.getMessage());
} finally {
    System.debug('finally는 항상 실행된다');
}
delete [SELECT Id FROM Account WHERE Name LIKE 'E7%'];
