/**
 * 05~07편: Account 트리거 로직.
 * - before insert/update: 이름 앞뒤 공백 제거, 금지어가 있으면 addError(07편)
 * - after update: 이름이 바뀌면 Description에 기록한다. 그 기록 update가 트리거를 다시 부르므로
 *   자기가 일으킨 update 동안만 건너뛴다(06편). 처리한 ID를 Set에 모아 막는 방식은
 *   같은 트랜잭션의 다른 정상 update까지 건너뛰는 문제가 있었다.
 * - debugContext가 true면 트리거 컨텍스트 변수를 남긴다(05편)
 */
public with sharing class AccountTriggerHandler extends TriggerHandler {
    public static Boolean debugContext = false;
    @TestVisible private static Boolean writingDescription = false;
    @TestVisible private static Integer afterUpdateRuns = 0;

    protected override String getName() { return 'AccountTriggerHandler'; }

    protected override void beforeInsert() {
        logContext();
        normalize((List<Account>) Trigger.new);
    }

    protected override void beforeUpdate() {
        logContext();
        normalize((List<Account>) Trigger.new);
    }

    protected override void beforeDelete() { logContext(); }
    protected override void afterInsert() { logContext(); }
    protected override void afterDelete() { logContext(); }
    protected override void afterUndelete() { logContext(); }

    protected override void afterUpdate() {
        logContext();
        afterUpdateRuns++;
        if (writingDescription) {
            return; // 아래 update toTouch가 다시 부른 실행 → 건너뛴다
        }
        List<Account> toTouch = new List<Account>();
        for (Account a : (List<Account>) Trigger.new) {
            Account old = (Account) Trigger.oldMap.get(a.Id);
            if (a.Name != old.Name) {
                toTouch.add(new Account(Id = a.Id, Description = '이름 변경: ' + old.Name + ' → ' + a.Name));
            }
        }
        if (!toTouch.isEmpty()) {
            writingDescription = true;
            try {
                update toTouch; // 같은 레코드를 다시 수정 → 트리거가 다시 실행된다
            } finally {
                writingDescription = false;
            }
        }
    }

    private void normalize(List<Account> accounts) {
        for (Account a : accounts) {
            if (a.Name != null) {
                a.Name = a.Name.trim();
                if (a.Name.containsIgnoreCase('blocked')) {
                    a.Name.addError('이름에 금지어(blocked)를 쓸 수 없다.');
                }
            }
        }
    }

    private void logContext() {
        if (!debugContext) {
            return;
        }
        Integer size = Trigger.new != null ? Trigger.new.size() : Trigger.old.size();
        System.debug(Trigger.operationType + ' size=' + size
            + ' isBefore=' + Trigger.isBefore + ' new=' + (Trigger.new != null)
            + ' old=' + (Trigger.old != null)
            + ' newMap=' + (Trigger.newMap != null) + ' oldMap=' + (Trigger.oldMap != null));
    }
}
