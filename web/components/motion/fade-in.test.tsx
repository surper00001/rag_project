import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { FadeIn } from "@/components/motion/fade-in";

describe("FadeIn", () => {
  it("渲染子内容", () => {
    render(
      <FadeIn>
        <div>hello-motion</div>
      </FadeIn>
    );
    expect(screen.getByText("hello-motion")).toBeInTheDocument();
  });
});
