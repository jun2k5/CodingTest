// 09편: 실제 org에서는 Queueable을 이어 붙일 수 있다(테스트와 다르다)
List<Account> accs = new List<Account>{ new Account(Name = 'A9 하나'), new Account(Name = 'A9 둘') };
insert accs;
delete [SELECT Id FROM Integration_Log__c WHERE Source__c = 'EnrichJob'];
Id jobId = System.enqueueJob(new AsyncDemo.EnrichJob(accs, true));
System.debug('enqueue 직후 상태=' + [SELECT Status FROM AsyncApexJob WHERE Id = :jobId].Status);
