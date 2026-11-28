/**
 * 06편: 성사된(Closed Won) 영업 기회 금액을 Account.Total_Won_Amount__c에 합산한다.
 * 바뀐 Account만 모아 집계 쿼리 1번 + update 1번으로 처리한다(대량 처리, 04편).
 */
public with sharing class OpportunityTriggerHandler extends TriggerHandler {
    protected override String getName() { return 'OpportunityTriggerHandler'; }

    protected override void afterInsert() { recalc(Trigger.new); }
    protected override void afterUpdate() { recalc(Trigger.new, Trigger.old); }
    protected override void afterDelete() { recalc(Trigger.old); }
    protected override void afterUndelete() { recalc(Trigger.new); }

    private void recalc(List<SObject> a, List<SObject> b) {
        List<SObject> all = new List<SObject>(a);
        all.addAll(b);
        recalc(all);
    }

    private void recalc(List<SObject> opps) {
        Set<Id> accountIds = new Set<Id>();
        for (SObject o : opps) {
            Id accId = (Id) o.get('AccountId');
            if (accId != null) {
                accountIds.add(accId);
            }
        }
        if (accountIds.isEmpty()) {
            return;
        }
        Map<Id, Decimal> totals = new Map<Id, Decimal>();
        for (Id accId : accountIds) {
            totals.put(accId, 0);
        }
        for (AggregateResult r : [
            SELECT AccountId accId, SUM(Amount) total
            FROM Opportunity
            WHERE AccountId IN :accountIds AND IsWon = true
            GROUP BY AccountId
        ]) {
            totals.put((Id) r.get('accId'), (Decimal) r.get('total'));
        }
        List<Account> updates = new List<Account>();
        for (Id accId : totals.keySet()) {
            updates.add(new Account(Id = accId, Total_Won_Amount__c = totals.get(accId)));
        }
        update updates;
    }
}
