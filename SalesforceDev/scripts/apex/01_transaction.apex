// 01편: 한 번의 실행 = 한 트랜잭션. savepoint로 일부만 되돌린다.
Account a = new Account(Name = 'TX keep');
insert a;
System.debug('1) insert 후 DML 문 수=' + Limits.getDmlStatements() + ', SOQL 수=' + Limits.getQueries());
Savepoint sp = Database.setSavepoint();
insert new Account(Name = 'TX drop');
System.debug('2) savepoint 뒤 insert → TX 개수=' + [SELECT COUNT() FROM Account WHERE Name LIKE 'TX%']);
Database.rollback(sp);
System.debug('3) rollback(sp) 후 TX 개수=' + [SELECT COUNT() FROM Account WHERE Name LIKE 'TX%']);
delete a;
System.debug('4) 정리 후 TX 개수=' + [SELECT COUNT() FROM Account WHERE Name LIKE 'TX%']);
