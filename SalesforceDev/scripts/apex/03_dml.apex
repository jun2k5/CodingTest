// 03편: 부분 성공과 upsert
List<Account> accs = new List<Account>{ new Account(Name = 'D3 하나'), new Account(), new Account(Name = 'D3 셋') };
for (String line : DmlService.insertAllowPartial(accs)) { System.debug('insert(allOrNone=false) ' + line); }
try {
    insert new List<Account>{ new Account(Name = 'D3 넷'), new Account() };
} catch (DmlException e) {
    System.debug('insert(기본) 예외: ' + e.getDmlType(0) + ' 행=' + e.getDmlIndex(0) + ' 필드=' + e.getDmlFieldNames(0));
}
System.debug('D3 개수=' + [SELECT COUNT() FROM Account WHERE Name LIKE 'D3%']);
for (String line : DmlService.upsertByExternalId(new List<Account>{ new Account(Name = 'D3 외부1', External_Id__c = 'D3-1') })) {
    System.debug('upsert 1차 ' + line);
}
for (String line : DmlService.upsertByExternalId(new List<Account>{
        new Account(Name = 'D3 외부1 수정', External_Id__c = 'D3-1'), new Account(Name = 'D3 외부2', External_Id__c = 'D3-2') })) {
    System.debug('upsert 2차 ' + line);
}
delete [SELECT Id FROM Account WHERE Name LIKE 'D3%'];
