; Replace Daily.inc as one unit. DayState latches the other four measures.
[DayState]
Measure=Plugin
Plugin=Takt
Source=Daily
Field=DayState
Link=#Link#
DynamicVariables=1

[DayGuid]
Measure=Plugin
Plugin=Takt
Source=Daily
Field=DayGuid
Link=#Link#
DynamicVariables=1

[LocalDate]
Measure=Plugin
Plugin=Takt
Source=Daily
Field=LocalDate
Link=#Link#
DynamicVariables=1

[InBytes]
Measure=Plugin
Plugin=Takt
Source=Daily
Field=InBytes
Link=#Link#
DynamicVariables=1

[OutBytes]
Measure=Plugin
Plugin=Takt
Source=Daily
Field=OutBytes
Link=#Link#
DynamicVariables=1
