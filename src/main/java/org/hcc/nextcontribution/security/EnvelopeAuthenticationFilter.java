package org.hcc.nextcontribution.security;

import java.io.IOException;
import java.util.List;
import jakarta.servlet.*;
import jakarta.servlet.http.*;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.filter.OncePerRequestFilter;

/** Dedicated secret authorizes only factory ingestion, never listing or reviewing. */
final class EnvelopeAuthenticationFilter extends OncePerRequestFilter {
    private final AccessPolicy policy;
    EnvelopeAuthenticationFilter(AccessPolicy policy){this.policy=policy;}
    @Override protected void doFilterInternal(HttpServletRequest req,HttpServletResponse res,FilterChain chain)throws ServletException,IOException{
        if("POST".equals(req.getMethod()) && "/api/v1/contributions/envelopes".equals(req.getServletPath())
                && policy.envelopeTokenMatches(req.getHeader("X-NCT-Factory-Token")))
            SecurityContextHolder.getContext().setAuthentication(new UsernamePasswordAuthenticationToken("nextdeveloper-envelope",null,List.of()));
        chain.doFilter(req,res);
    }
}
