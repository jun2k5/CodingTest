// 06편: 핸들러 패턴 — 영업 기회 금액 합산과 재귀 방지
Account a = new Account(Name = 'R6 고객');
insert a;
insert new List<Opportunity>{
    new Opportunity(Name = 'R6 a', AccountId = a.Id, Amount = 300, StageName = 'Closed Won', CloseDate = Date.today()),
    new Opportunity(Name = 'R6 b', AccountId = a.Id, Amount = 200, StageName = 'Prospecting', CloseDate = Date.today())
};
System.debug('성사 합계=' + [SELECT Total_Won_Amount__c FROM Account WHERE Id = :a.Id].Total_Won_Amount__c);
Opportunity b = [SELECT Id FROM Opportunity WHERE Name = 'R6 b'];
b.StageName = 'Closed Won';
update b;
System.debug('b 성사 후 합계=' + [SELECT Total_Won_Amount__c FROM Account WHERE Id = :a.Id].Total_Won_Amount__c);
a.Name = 'R6 고객(변경)';
update a;
System.debug('이름 변경 후 Description=' + [SELECT Description FROM Account WHERE Id = :a.Id].Description);
// 성사된 영업 기회가 있는 고객은 바로 삭제할 수 없다(DELETE_FAILED). 기회를 먼저 지운다.
delete [SELECT Id FROM Opportunity WHERE AccountId = :a.Id];
delete a;
