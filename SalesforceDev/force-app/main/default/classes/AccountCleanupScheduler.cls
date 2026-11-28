/**
 * 10편: Schedulable. 정해진 시각에 배치를 시작한다.
 * System.schedule('이름', '0 0 2 * * ?', new AccountCleanupScheduler('ACME'));  // 매일 02:00
 */
public with sharing class AccountCleanupScheduler implements Schedulable {
    private final String namePrefix;

    public AccountCleanupScheduler(String namePrefix) {
        this.namePrefix = namePrefix;
    }

    public void execute(SchedulableContext ctx) {
        Database.executeBatch(new AccountCleanupBatch(namePrefix), 200);
    }
}
