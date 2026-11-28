trigger AccountChangeTrigger on AccountChangeEvent (after insert) {
    AccountChangeHandler.handle(Trigger.new);
}
