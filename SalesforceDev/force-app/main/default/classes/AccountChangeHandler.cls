/**
 * 18편: 변경 데이터 캡처(CDC) 구독. Account가 바뀔 때마다 AccountChangeEvent가 오고,
 * 바뀐 필드 목록을 연동 로그에 남긴다(외부 시스템에 변경을 알리는 출발점).
 */
public with sharing class AccountChangeHandler {

    public static void handle(List<AccountChangeEvent> events) {
        List<Integration_Log__c> logs = new List<Integration_Log__c>();
        for (AccountChangeEvent e : events) {
            EventBus.ChangeEventHeader h = e.ChangeEventHeader;
            List<String> fields = new List<String>(h.changedFields);
            fields.sort();
            logs.add(new Integration_Log__c(
                Source__c = 'AccountCDC',
                Status__c = 'Success',
                Record_Count__c = h.recordIds.size(),
                Message__c = h.changeType + ' fields=' + String.join(fields, ',')
            ));
        }
        insert as system logs; // 구독 트리거는 Automated Process 사용자로 돈다. 로그는 시스템 모드로 쓴다(08편)
    }
}
