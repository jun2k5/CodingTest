// 05편: 트리거 컨텍스트 변수
AccountTriggerHandler.debugContext = true;
List<Account> accs = new List<Account>{ new Account(Name = 'T5 하나'), new Account(Name = 'T5 둘') };
System.debug('--- insert 2건');
insert accs;
System.debug('--- update 1건(Rating만)');
update new Account(Id = accs[0].Id, Rating = 'Hot');
System.debug('--- delete 1건');
delete accs[1];
System.debug('--- undelete 1건');
undelete accs[1];
AccountTriggerHandler.debugContext = false;
delete accs;
