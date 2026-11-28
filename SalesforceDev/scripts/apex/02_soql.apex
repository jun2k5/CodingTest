// 02편: 관계 쿼리, 집계, 바인드
List<Account> accs = new List<Account>{
    new Account(Name = 'Q2 가나', Industry = 'Banking'),
    new Account(Name = 'Q2 다라', Industry = 'Banking'),
    new Account(Name = 'Q2 마바', Industry = 'Retail')
};
insert accs;
insert new List<Contact>{
    new Contact(LastName = '김', AccountId = accs[0].Id),
    new Contact(LastName = '이', AccountId = accs[0].Id),
    new Contact(LastName = '박', AccountId = accs[2].Id)
};
for (Account a : QueryService.accountsWithContacts('Q2')) {
    List<String> names = new List<String>();
    for (Contact c : a.Contacts) { names.add(c.LastName); }
    System.debug('부모→자식 ' + a.Name + ': ' + names);
}
for (Contact c : QueryService.contactsWithAccount('Q2')) {
    System.debug('자식→부모 ' + c.LastName + ' → ' + c.Account.Name + ' (' + c.Account.Industry + ')');
}
for (AggregateResult r : QueryService.countByIndustry('Q2')) {
    System.debug('집계 ' + r.get('Industry') + ' = ' + r.get('cnt'));
}
System.debug('바인드 검색 Q2 → ' + QueryService.searchByName('Q2').size() + '건');
System.debug('따옴표 섞인 입력 → ' + QueryService.searchByName('x\' OR Name LIKE \'%').size() + '건');
System.debug('이 실행의 SOQL 사용 수=' + Limits.getQueries());
delete accs;
