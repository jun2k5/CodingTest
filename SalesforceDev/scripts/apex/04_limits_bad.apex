// 04편: 반복문 안의 SOQL — 101번째 쿼리에서 실패
List<Account> accs = new List<Account>();
for (Integer i = 0; i < 150; i++) { accs.add(new Account(Name = 'L4 ' + i)); }
insert accs;
Integer done = 0;
for (Account a : accs) {
    Integer c = [SELECT COUNT() FROM Contact WHERE AccountId = :a.Id];
    done++;
}
System.debug('여기까지 오지 못한다 done=' + done);
