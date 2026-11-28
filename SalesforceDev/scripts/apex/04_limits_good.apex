// 04편: 같은 일을 쿼리 1번으로(대량 처리)
List<Account> accs = new List<Account>();
for (Integer i = 0; i < 150; i++) { accs.add(new Account(Name = 'L4 ' + i)); }
insert accs;
Map<Id, Integer> contactCount = new Map<Id, Integer>();
for (AggregateResult r : [SELECT AccountId accId, COUNT(Id) c FROM Contact WHERE AccountId IN :accs GROUP BY AccountId]) {
    contactCount.put((Id) r.get('accId'), (Integer) r.get('c'));
}
System.debug('고객 ' + accs.size() + '곳 처리, SOQL ' + Limits.getQueries() + '/' + Limits.getLimitQueries()
    + ', DML 문 ' + Limits.getDmlStatements() + '/' + Limits.getLimitDmlStatements()
    + ', DML 행 ' + Limits.getDmlRows() + '/' + Limits.getLimitDmlRows());
delete accs;
