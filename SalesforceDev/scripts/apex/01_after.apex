// 01편: 앞 실행(예외로 끝남)이 넣은 레코드가 남았는지 확인
System.debug('다음 실행에서 UNH 개수=' + [SELECT COUNT() FROM Account WHERE Name LIKE 'UNH%']);
