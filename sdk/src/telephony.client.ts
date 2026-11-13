import axios from "axios";
import {
	crmMutationConfig,
	type CrmRequestContext,
} from "./crm-request-context";
import type {
	TelephonyCall,
	TelephonyCallPreparation,
	TelephonyCallEvent,
	TelephonyOperatorState,
	TelephonyPauseCommand,
	TelephonyQualityCommand,
	TelephonyFinishCommand,
	TelephonyFinishReceipt,
} from "./types/telephony.types";
/** Immutable session context; never refreshes credentials or repeats a write. */
export default class TelephonyClient {
	private readonly context: Readonly<CrmRequestContext>;
	private readonly http;
	constructor(baseUrl: string, context: CrmRequestContext) {
		this.context = Object.freeze({ ...context });
		this.http = axios.create({
			baseURL: baseUrl,
			timeout: 45000,
			maxRedirects: 0,
		});
	}
	private async read<T>(path: string) {
		return (
			await this.http.get<{ data: T }>(
				`/api${path}`,
				crmMutationConfig(this.context),
			)
		).data.data;
	}
	private async write<T>(
		path: string,
		input: unknown,
		method: "POST" | "PUT" | "PATCH" = "POST",
	) {
		return (
			await this.http.request<{ data: T }>({
				...crmMutationConfig(this.context),
				method,
				url: `/api${path}`,
				data: input,
			})
		).data.data;
	}
	operatorState() {
		return this.read<TelephonyOperatorState>("/telephony/operator-state");
	}
	prepareCall(input: TelephonyCallPreparation) {
		return this.write("/telephony/calls", input);
	}
	reportCall(input: TelephonyCallEvent) {
		return this.write(
			`/telephony/calls/${encodeURIComponent(input.callId)}/events`,
			input,
		);
	}
	listCalls(operatorId?: number) {
		return this.read<{ calls: TelephonyCall[] }>(
			`/telephony/calls${operatorId ? `?operatorId=${operatorId}` : ""}`,
		);
	}
	reviewCall(callId: string, input: TelephonyQualityCommand) {
		return this.write<{ version: number }>(
			`/telephony/calls/${encodeURIComponent(callId)}/quality`,
			input,
			"PUT",
		);
	}
	pause(input: TelephonyPauseCommand) {
		return this.write<TelephonyOperatorState>(
			"/telephony/operator-state/actions",
			input,
		);
	}
	finish(scheduleId: number, input: TelephonyFinishCommand) {
		return this.write<TelephonyFinishReceipt>(
			`/customers/schedules/telephony/${scheduleId}/finish-v2`,
			input,
			"PATCH",
		);
	}
	finishStatus(scheduleId: number, operationId: string) {
		return this.read<{
			status: "applied" | "not_confirmed";
			receipt?: TelephonyFinishReceipt;
		}>(
			`/customers/schedules/telephony/${scheduleId}/finish-v2/${encodeURIComponent(operationId)}`,
		);
	}
}
