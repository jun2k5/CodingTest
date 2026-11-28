// 09편: 몇 초 뒤 확인
for (AsyncApexJob j : [SELECT ApexClass.Name, JobType, Status FROM AsyncApexJob
                       WHERE JobType = 'Queueable' ORDER BY CreatedDate DESC LIMIT 2]) {
    System.debug(j.ApexClass.Name + ' ' + j.JobType + ' ' + j.Status);
}
for (Account a : [SELECT Name, Description FROM Account WHERE Name LIKE 'A9%' ORDER BY Name]) {
    System.debug(a.Name + ': ' + a.Description);
}
System.debug('이어 붙인 LogJob이 남긴 로그=' + [SELECT COUNT() FROM Integration_Log__c WHERE Source__c = 'EnrichJob']);
delete [SELECT Id FROM Account WHERE Name LIKE 'A9%'];
