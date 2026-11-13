export type CallQuality = "RUIM" | "MÉDIA" | "BOA";
export interface TelephonyCallPreparation {
	callId: string;
	direction: "incoming" | "outgoing";
	number: string;
	scheduleId?: number;
}
export interface TelephonyCallEvent {
	callId: string;
	eventId: string;
	type:
		| "sent"
		| "ringing"
		| "answered"
		| "ended"
		| "failed"
		| "rejected"
		| "transferred";
	occurredAt: string;
	detail?: string;
	sipCallId?: string;
}
export interface TelephonyCall {
	callId: string;
	operatorId: number;
	direction: "incoming" | "outgoing";
	number: string;
	scheduleId: number | null;
	state: string;
	preparedAt: string;
	sentAt: string | null;
	answeredAt: string | null;
	endedAt: string | null;
	rating: CallQuality | null;
	comment: string;
	reviewVersion: number;
	cursor: string;
}
export interface TelephonyOperatorState {
	enabled: boolean;
	state: "available" | "pending" | "paused";
	version: number;
	activeCallId?: string | null;
	reasonId?: number | null;
	startedAt?: string | null;
	maxSeconds?: number;
	reasons: Array<{
		id: number;
		name: string;
		maxSeconds: number;
		productive: string;
	}>;
	pbx?: { status: string; detail?: string | null };
	serverNow: string;
}
export interface TelephonyPauseCommand {
	operationId: string;
	kind:
		| "now"
		| "after_attendance"
		| "cancel_pending"
		| "resume"
		| "change_reason"
		| "release_lost"
		| "retry_pbx";
	// A PBX retry is an explicit, idempotent intent; never a blind replay of the AMI action.
	expectedVersion: number;
	reasonId?: number;
	occurredAt?: string;
	confirmNoCall?: boolean;
}
export interface TelephonyQualityCommand {
	operationId: string;
	rating: CallQuality | null;
	comment: string;
	expectedVersion: number;
}
export interface TelephonyFinishCommand {
	operationId: string;
	resultId: number;
	observation: string;
	callId?: string;
	scheduleDate?: string;
	redialPhone?: string;
	delegateOperatorId?: number;
	phaseContactId?: number;
	priority?: boolean;
	confirmInactivation?: boolean;
	proposalValue?: string;
	cancelProposals?: Array<{ id: number; version: string }>;
	survey?: {
		questions: Array<{ id: number; description: string }>;
		answers: Array<{ questionId: number; rating: number | null }>;
	};
	sale?: {
		description: string;
		value: string;
		paymentMethod: string;
		proposalIds: number[];
	};
}
export interface TelephonyFinishReceipt {
	operationId: string;
	scheduleId: number;
	successorScheduleId: number | null;
	historyId: number;
	saleId: number | null;
	finishedAt: string;
}
