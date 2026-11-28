// 10편: 배치가 끝난 뒤 확인
AsyncApexJob j = [SELECT Status, JobItemsProcessed, TotalJobItems, NumberOfErrors FROM AsyncApexJob
                  WHERE ApexClass.Name = 'AccountCleanupBatch' ORDER BY CreatedDate DESC LIMIT 1];
System.debug('상태=' + j.Status + ' 처리한 묶음=' + j.JobItemsProcessed + '/' + j.TotalJobItems + ' 오류=' + j.NumberOfErrors);
Integration_Log__c log = [SELECT Record_Count__c, Message__c FROM Integration_Log__c WHERE Source__c = 'AccountCleanupBatch'];
System.debug('finish 로그: 건수=' + log.Record_Count__c + ' ' + log.Message__c);
System.debug('Rating=Cold 고객=' + [SELECT COUNT() FROM Account WHERE Name LIKE 'B10%' AND Rating = 'Cold']);
delete [SELECT Id FROM Account WHERE Name LIKE 'B10%'];
