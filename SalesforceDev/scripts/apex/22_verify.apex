// 22편 모의 문제 1: 코드 문제 정답 확인
Integer q1 = 7 / 2;
System.debug('Q1 ' + q1);

System.debug('Q2 ' + ('abc' == 'ABC') + ' ' + 'abc'.equals('ABC'));

Set<String> s3 = new Set<String>{ 'a', 'A', 'a' };
System.debug('Q3 ' + s3.size());

Map<String, Integer> m4 = new Map<String, Integer>();
m4.put('k', 1);
m4.put('k', 2);
System.debug('Q4 ' + m4.size() + ' ' + m4.get('k'));

Account a5 = null;
System.debug('Q5 ' + a5?.Name);

Integer q6 = 2147483647;
q6 = q6 + 1;
System.debug('Q6 ' + q6);

System.debug('Q7 ' + Date.newInstance(2026, 1, 31).addMonths(1));

String n8 = null;
System.debug('Q8 ' + String.valueOf(n8) + ' ' + (n8 + 'x'));

List<Integer> l9 = new List<Integer>{ 1, 2, 3 };
try {
    Integer x = l9[3];
} catch (ListException e) {
    System.debug('Q9 ListException');
}

List<String> order10 = new List<String>();
try {
    order10.add('try');
    Integer z = 0;
    Integer y = 1 / z;
    order10.add('after');
} catch (MathException e) {
    order10.add('catch');
} finally {
    order10.add('finally');
}
System.debug('Q10 ' + order10);

Object o11 = new Account();
System.debug('Q11 ' + (o11 instanceof SObject) + ' ' + (o11 instanceof Contact));

Integer before12 = Limits.getDmlStatements();
List<Account> accs12 = new List<Account>{ new Account(Name = 'V22 a'), new Account(), new Account(Name = 'V22 c') };
Database.SaveResult[] rs12 = Database.insert(accs12, false);
Integer ok12 = 0;
for (Database.SaveResult r : rs12) { if (r.isSuccess()) ok12++; }
System.debug('Q12 성공=' + ok12 + ' DML문=' + (Limits.getDmlStatements() - before12));
delete [SELECT Id FROM Account WHERE Name LIKE 'V22%'];

String q13 = 'Apex';
switch on q13 {
    when 'apex' { System.debug('Q13 소문자'); }
    when 'Apex' { System.debug('Q13 그대로'); }
    when else { System.debug('Q13 기타'); }
}

Decimal d14 = 2.5;
System.debug('Q14 ' + d14.round() + ' ' + Decimal.valueOf('3.5').round() + ' ' + Decimal.valueOf('2.5').round(System.RoundingMode.HALF_UP));

List<Integer> l15 = new List<Integer>{ 3, 1, 2 };
List<Integer> copy15 = l15;
copy15.sort();
System.debug('Q15 ' + l15);
