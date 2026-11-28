// 23편 모의 문제 2: 코드 문제 정답 확인
try {
    Account a1 = [SELECT Id FROM Account WHERE Name = 'V23 없는 이름'];
} catch (QueryException e) {
    System.debug('Q1 QueryException');
}

System.debug('Q2 ' + Limits.getLimitQueries() + ' ' + Limits.getLimitDmlStatements() + ' ' + Limits.getLimitQueryRows());

List<Account> dup3 = new List<Account>{
    new Account(Name = 'V23 x', External_Id__c = 'V23-D'), new Account(Name = 'V23 y', External_Id__c = 'V23-D') };
Database.UpsertResult[] r3 = Database.upsert(dup3, Account.External_Id__c, false);
System.debug('Q3 ' + r3[0].isSuccess() + ' ' + r3[1].isSuccess() + ' ' + (r3[0].isSuccess() ? '' : String.valueOf(r3[0].getErrors()[0].getStatusCode())));

System.debug('Q4 ' + 'Hello'.substring(1, 3) + ' ' + 'Hello'.left(2) + ' ' + 'a,b,,c'.split(',').size());

Account acc5 = new Account(Name = 'V23 부모');
insert acc5;
List<SObject> mixed5 = new List<SObject>{ new Contact(LastName = 'V23 연락처', AccountId = acc5.Id), new Opportunity(Name = 'V23 기회', AccountId = acc5.Id, StageName = 'Prospecting', CloseDate = Date.today()) };
insert mixed5;
System.debug('Q5 ' + (mixed5[0].Id != null) + ' ' + (mixed5[1].Id != null));

Integer i6;
try {
    Integer j = i6 + 1;
} catch (NullPointerException e) {
    System.debug('Q6 NullPointerException');
}

Boolean b7;
try {
    if (b7) { System.debug('Q7 true'); } else { System.debug('Q7 false'); }
} catch (NullPointerException e) {
    System.debug('Q7 NullPointerException');
}

Integer c8 = [SELECT COUNT() FROM Contact WHERE AccountId = :acc5.Id];
AggregateResult ar8 = [SELECT COUNT(Id) n FROM Contact WHERE AccountId = :acc5.Id];
System.debug('Q8 ' + c8 + ' ' + ar8.get('n'));

Savepoint sp9 = Database.setSavepoint();
Account t9 = new Account(Name = 'V23 되돌림');
insert t9;
Database.rollback(sp9);
System.debug('Q9 ' + (t9.Id != null) + ' ' + [SELECT COUNT() FROM Account WHERE Name = 'V23 되돌림']);

Map<Id, Account> m10 = new Map<Id, Account>([SELECT Id, Name FROM Account WHERE Name LIKE 'V23%']);
System.debug('Q10 ' + m10.size() + ' ' + m10.containsKey(acc5.Id));

List<Contact> parentFields11 = [SELECT LastName, Account.Name FROM Contact WHERE AccountId = :acc5.Id];
Contact noParent11 = new Contact(LastName = 'x');
System.debug('Q11 ' + parentFields11[0].Account.Name + ' ' + noParent11.Account);

String s12 = 'Name';
String soql12 = 'SELECT ' + s12 + ' FROM Account WHERE Id = :acc5Id';
Id acc5Id = acc5.Id;
System.debug('Q12 ' + ((Account) Database.query(soql12)[0]).Name);

List<Integer> nums13 = new List<Integer>{ 5, 3, 8 };
Integer sum13 = 0;
for (Integer n : nums13) { if (n == 3) { continue; } sum13 += n; }
System.debug('Q13 ' + sum13);

System.debug('Q14 ' + Schema.SObjectType.Account.fields.External_Id__c.isExternalId() + ' ' + Schema.SObjectType.Account.fields.External_Id__c.isUnique());

delete [SELECT Id FROM Opportunity WHERE Name LIKE 'V23%'];
delete [SELECT Id FROM Account WHERE Name LIKE 'V23%'];
System.debug('Q15 정리 후 ' + [SELECT COUNT() FROM Contact WHERE LastName LIKE 'V23%']);
