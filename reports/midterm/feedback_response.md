Feedback Received:
1. 
**Context: **Baseline: We prompted gpt-4o-mini to extract commitments from meetings. Many of the meetings returned nothing "[]" even though there were clearly commitments in them. 
**Prof Feedback:** Prof thinks this might be due to weak model choice gpt-4o-mini OR/AND bad llm call prompt
**Solution:** We can easily re-run this with better prompt and better model. 

2. **Context:** Our MeetingBank Dataset doesn't have revisions even when we annotated meetings right after each other. It also doesn't have speaker labels. 
**Prof Feedback:** Having no revisions in commitments is a MAJOR PROBLEM. The prof recommends we switch to a release with speaker turns(pretty sure doesn't exist), or adding AMI (AMI Meeting Corpus: a research dataset of recorded and transcribed meetings among small groups of participants.)
**Solution:** We kind of are required to add AMI. (Adding this would mean having to do more annotations, making tracker compatible for both). I don't think we have any other choice than doing this.
3. **Context:** We only have 35 records from 5 meetings by one annotator. 
**Prof Feedback:** Too little data. She wants us to have atleast 25 meetings and 200 records. She want's all of this to be double-annotated. Then she wants us to calculate Cohen’s κ (kappa), a score for agreement that adjusts for how often people might agree by chance for force (force of commitment) and status (completed, in-progress, etc). 
**Solution:** We should try to have half MeetingBank 100 records 13 meetings. Half AMI 12 meetings. Altogether, 200 records at least. All double-annotated. 

4. **Context:** For each commitment we are matching AI answer to human-labeled answer (match.py). When doing this, we look if quoted words look similar 60% and do action and object look similar 40%. If combined score >=60% it's a match. 
**Prof Feedback:** This inherently makes summarize-then-extract commitments underperform by design. Because summarize commitments won't fit the "look similar 60%" criteria potentially. Eg: "I'll send the report" can be rephrased as "the report will be delivered". She recommends we do 2 things, 1. do matching based on action and object + owner when it's known. And/or have human decide ambiguous matches. 2. Make sure cited evide by AI is supported by original transcript. Measure this criterion. She wants us to add this second matching method on top of the original matching method and compare the two matching methods. 
**Solution:** We add match2.py to do matching based on action, objection + owner if available. Create accuracy metric for AI correcting citing from transcript. Then do comparision between both the matching methods. 

**Prof Ending thoughts:** "Honestly, the one change that would make this matter most is getting real revisions into the data. Plans that change are the case your whole design is for, and they're not in your data yet."