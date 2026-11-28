// 10편: 450건을 범위 200으로 배치 실행 → execute 3번
List<Account> accs = new List<Account>();
for (Integer i = 0; i < 450; i++) { accs.add(new Account(Name = 'B10 ' + i)); }
insert accs;
delete [SELECT Id FROM Integration_Log__c WHERE Source__c = 'AccountCleanupBatch'];
Id jobId = Database.executeBatch(new AccountCleanupBatch('B10'), 200);
System.debug('배치 시작, 상태=' + [SELECT Status FROM AsyncApexJob WHERE Id = :jobId].Status);
