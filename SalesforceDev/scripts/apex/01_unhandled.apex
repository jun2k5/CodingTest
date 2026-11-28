// 01편: 처리하지 않은 예외가 나면 이 실행에서 한 DML이 모두 취소된다.
insert new Account(Name = 'UNH 1');
System.debug('insert 직후 UNH 개수=' + [SELECT COUNT() FROM Account WHERE Name LIKE 'UNH%']);
Integer zero = 0;
Integer boom = 10 / zero;
System.debug('여기는 실행되지 않는다');
